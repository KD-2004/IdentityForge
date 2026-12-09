"""Interactive Playwright functional UI tests + metric consistency + screenshot capture across all 4 portals."""

from __future__ import annotations

import json
from pathlib import Path

import httpx
from playwright.sync_api import sync_playwright

SCREENSHOT_DIR = Path(__file__).resolve().parents[2] / "screenshots"

# Live service endpoints
MASTER_API = "http://127.0.0.1:8000"
IGA_API = "http://127.0.0.1:8001"
ZT_API = "http://127.0.0.1:8002"
PAM_API = "http://127.0.0.1:8003"


def verify_all_uis() -> None:
    SCREENSHOT_DIR.mkdir(parents=True, exist_ok=True)

    # Fetch authoritative API metrics BEFORE browser assertions so UI parity is proven strictly
    iga_tok = httpx.post(f"{IGA_API}/api/auth/dev-token", params={"username": "qa", "role": "iga-admin"}, timeout=5).json()["access_token"]
    pam_tok = httpx.post(f"{PAM_API}/api/auth/dev-token", params={"username": "qa", "role": "it-sysadmin"}, timeout=5).json()["access_token"]
    master_ov = httpx.get(f"{MASTER_API}/api/master/overview", timeout=15).json()
    iga_metrics = httpx.get(f"{IGA_API}/api/dashboard/metrics", headers={"Authorization": f"Bearer {iga_tok}"}, timeout=10).json()
    pam_metrics = httpx.get(f"{PAM_API}/api/dashboard/metrics", headers={"Authorization": f"Bearer {pam_tok}"}, timeout=10).json()
    zt_overview = httpx.get(f"{ZT_API}/api/admin/overview", timeout=10).json()

    assert master_ov["total_identities"] == iga_metrics["total_identities"] >= 500, (master_ov, iga_metrics)
    assert master_ov["privileged_accounts"] == pam_metrics["privileged_identities"] >= 7, (master_ov, pam_metrics)
    assert zt_overview["total_users"] >= 1 and zt_overview["keycloak_connected"] is True, zt_overview

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)

        # ------------------------------------------------------------------
        # 1. MASTER DASHBOARD (:3000) — Overview metrics, Identity 360 lookup, Report gen
        # ------------------------------------------------------------------
        ctx = browser.new_context(viewport={"width": 1440, "height": 900})
        page = ctx.new_page()
        errors: list[str] = []
        page.on("pageerror", lambda err: errors.append(str(err)))
        page.goto("http://127.0.0.1:3000", wait_until="domcontentloaded", timeout=25000)
        page.wait_for_function(
            f"() => document.body && document.body.innerText.includes('{master_ov['total_identities']}')",
            timeout=15000,
        )
        assert "IdentityForge Master Console" in page.locator("body").inner_text()
        page.screenshot(path=str(SCREENSHOT_DIR / "01-master-dashboard.png"), full_page=True)

        # Test interactive Unified Identity Inspection form (EMP-0006 -> rahul.sharma)
        lookup_input = page.locator("form input").first
        lookup_input.fill("EMP-0006")
        page.locator('form button[type="submit"]').click()
        page.wait_for_function("() => document.body && document.body.innerText.includes('rahul.sharma')", timeout=10000)

        # Test "Export 9 Compliance Reports" button
        page.locator('button:has-text("Export 9 Compliance Reports")').click()
        page.wait_for_function("() => document.body && document.body.innerText.includes('Generated 9 compliance reports')", timeout=15000)
        assert not errors, f"Master UI page errors: {errors}"
        ctx.close()

        # ------------------------------------------------------------------
        # 2. IDENTITY360 IGA (:3001) — Every tab + Search + Reconciliation button
        # ------------------------------------------------------------------
        ctx2 = browser.new_context(viewport={"width": 1440, "height": 900})
        p2 = ctx2.new_page()
        err2: list[str] = []
        p2.on("pageerror", lambda err: err2.append(str(err)))
        p2.goto("http://127.0.0.1:3001", wait_until="domcontentloaded", timeout=25000)
        p2.wait_for_function(
            f"() => document.body && document.body.innerText.includes('{iga_metrics['total_identities']}')",
            timeout=15000,
        )
        p2.screenshot(path=str(SCREENSHOT_DIR / "02-identity360-iga.png"), full_page=True)

        for tab_label in [
            "Identity Inventory",
            "Lifecycle Events",
            "Roles & Policies",
            "Access Requests",
            "Reconciliation",
            "Certification",
            "Service Desk",
            "Reports & Audit",
        ]:
            p2.locator(f'button:has-text("{tab_label}")').first.click()
            p2.wait_for_timeout(400)

        # Interactive Employee filter in Identity Inventory
        p2.locator('button:has-text("Identity Inventory")').first.click()
        p2.wait_for_timeout(300)
        p2.locator("input[placeholder*='Search' i], input").first.fill("rahul.sharma")
        p2.locator('button:has-text("Filter")').click()
        p2.wait_for_function("() => document.body && document.body.innerText.includes('EMP-0006')", timeout=10000)

        # Interactive Reconciliation Sweep button inside Reconciliation tab
        p2.locator('button:has-text("Reconciliation")').first.click()
        p2.wait_for_timeout(300)
        p2.locator('button:has-text("Execute Reconciliation Sweep")').click()
        p2.wait_for_timeout(2500)
        assert not err2, f"Identity360 page errors: {err2}"
        ctx2.close()

        # ------------------------------------------------------------------
        # 3. ZEROTRUST IAM PORTAL (:3002) — Keycloak PKCE Sign-In + Admin Console tab
        # ------------------------------------------------------------------
        ctx3 = browser.new_context(viewport={"width": 1440, "height": 900})
        p3 = ctx3.new_page()
        err3: list[str] = []
        p3.on("pageerror", lambda err: err3.append(str(err)))
        p3.goto("http://localhost:3002", wait_until="domcontentloaded", timeout=25000)
        p3.wait_for_function("() => document.body && document.body.innerText.includes('Enterprise Access Portal')", timeout=15000)

        # Sign In via Keycloak PKCE S256 button (arjun.mehta IT Sysadmin -> clean portal login without ephemeral passkey hardware)
        p3.locator('button:has-text("Sign In with Keycloak SSO")').click()
        p3.wait_for_selector("input#username", timeout=15000)
        p3.fill("input#username", "arjun.mehta")
        p3.fill("input#password", "NexoraUser2026!")
        p3.click('#kc-login, button[name="login"], input[name="login"]')
        p3.wait_for_function("() => document.body && document.body.innerText.includes('Welcome,')", timeout=25000)
        p3.wait_for_timeout(1200)
        p3.screenshot(path=str(SCREENSHOT_DIR / "03-zerotrust-portal.png"), full_page=True)

        # Switch to Admin / Operational Console view and verify federation & metrics
        p3.locator('button:has-text("Operational Console"), button:has-text("Admin Console")').first.click()
        p3.wait_for_timeout(1200)
        zt_admin_txt = p3.locator("body").inner_text()
        assert "nexora" in zt_admin_txt.lower() and "keycloak" in zt_admin_txt.lower()
        assert not err3, f"ZeroTrust page errors: {err3}"
        ctx3.close()

        # ------------------------------------------------------------------
        # 4. PRIVILEGEGUARD PAM (:3003) — All 5 tabs + Scan/Sweep buttons + Zero secret leak check
        # ------------------------------------------------------------------
        ctx4 = browser.new_context(viewport={"width": 1440, "height": 900})
        p4 = ctx4.new_page()
        err4: list[str] = []
        p4.on("pageerror", lambda err: err4.append(str(err)))
        p4.goto("http://127.0.0.1:3003", wait_until="domcontentloaded", timeout=25000)
        p4.wait_for_function("() => document.body && document.body.innerText.includes('linux-web-01')", timeout=15000)
        p4.screenshot(path=str(SCREENSHOT_DIR / "04-privilegeguard-pam.png"), full_page=True)

        for tab_id in ["jit", "leases", "sessions", "findings", "overview"]:
            p4.locator(f'button:has-text("{tab_id}")').first.click()
            p4.wait_for_timeout(500)
            body_l = p4.locator("body").inner_text()
            assert "ChangeMeJumpAsset2026!" not in body_l, "Plaintext secret exposed in DOM!"

        # Interactive Expire JIT/Leases & Run Wazuh Scan buttons
        p4.locator('button:has-text("Expire JIT/Leases")').click()
        p4.wait_for_timeout(1500)
        p4.locator('button:has-text("Run Wazuh Scan")').click()
        p4.wait_for_timeout(1500)
        assert not err4, f"PrivilegeGuard page errors: {err4}"
        ctx4.close()

        browser.close()

    print(
        json.dumps(
            {
                "status": "PASSED",
                "consistent_identities": master_ov["total_identities"],
                "consistent_privileged_accounts": master_ov["privileged_accounts"],
                "screenshots_refreshed": ["01-master-dashboard.png", "02-identity360-iga.png", "03-zerotrust-portal.png", "04-privilegeguard-pam.png"],
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    verify_all_uis()
