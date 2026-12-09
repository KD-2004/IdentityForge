<p align="center">
  <img src="./docs/assets/banners/identity360-banner.png" alt="Identity360 Enterprise IGA Banner" width="100%" />
</p>

<p align="center">
  <img src="./docs/assets/logos/identity360-logo.png" alt="Identity360 Logo" width="90" />
</p>

<h1 align="center">Identity360 — Enterprise Identity Governance &amp; Administration</h1>

<p align="center">
  <strong>Automated JML Lifecycle, RBAC/ABAC, Segregation of Duties, Access Certification &amp; ITSM Integration</strong>
</p>

<p align="center">
  <a href="./LICENSE"><img src="https://img.shields.io/badge/License-Apache%202.0-10B981.svg" alt="License: Apache 2.0"></a>
  <img src="https://img.shields.io/badge/Release-v1.0.0-0EA5E9.svg" alt="Release v1.0.0">
  <img src="https://img.shields.io/badge/Evolveum%20midPoint-4.9.9-0F766E.svg" alt="midPoint 4.9.9">
  <img src="https://img.shields.io/badge/Samba%20AD-LDAPS-14B8A6.svg" alt="Samba AD">
  <img src="https://img.shields.io/badge/GLPI-11.0.14-0284C7.svg" alt="GLPI 11">
</p>

<p align="center">
  <a href="https://github.com/KD-2004/IdentityForge">IdentityForge Master</a> ·
  <a href="https://github.com/KD-2004/ZeroTrust-IAM">ZeroTrust IAM</a> ·
  <a href="https://github.com/KD-2004/PrivilegeGuard">PrivilegeGuard</a> ·
  <a href="https://github.com/KD-2004/Identity360/releases/tag/v1.0.0">Release v1.0.0 &amp; Demo Video</a>
</p>

---

<p align="center">
  <img src="./docs/screenshots/01-iga-overview.png" alt="Identity360 IGA Dashboard showing live 507 identities and Samba AD/midPoint/GLPI health" width="100%" />
</p>

---

## Executive Overview

**Identity360** is the Identity Governance and Administration (IGA) pillar of [IdentityForge](https://github.com/KD-2004/IdentityForge), managing who should receive corporate access, why they need it, who approves it, and when it must be revoked for **Nexora Technologies** (`500+` synthetic employees).

- **Problem Solved:** Prevents orphaned accounts, privilege creep across department transfers, toxic Segregation of Duties (SoD) combinations, and unreviewed standing entitlements.
- **Enterprise Concepts Demonstrated:** Mirrors core governance workflows used in commercial IGA suites such as **SailPoint IdentityIQ** and **Saviynt** (authoritative HR feed, correlation, birthright provisioning, SoD policies, multi-stage approvals, reconciliation, and access certification) implemented directly with **Evolveum midPoint `4.9.9`**, **Samba AD DC**, **GLPI `11.0.14`**, and **Mailpit** — without claiming commercial SailPoint/Saviynt product integration.

---

## Key Metrics (Project vs Ecosystem)

- **Identity360 Scope:** `25/25` IGA modules (`I01–I25`) **Implemented and live verified** · `500+` synthetic employee records (`IT`, `Finance`, `HR`, `Sales`, `Operations`) · `10/10` pytest acceptance scenarios passed · `120s` automated reconciliation & expiry scheduler.
- **Ecosystem Context:** Part of the 24-container IdentityForge suite (`73` live-verified modules of `75`, `9` compliance reports, `18` incident runbooks, `₹0` licensing).

---

## Live Demonstration Video

<p align="center">
  <a href="https://github.com/KD-2004/Identity360/releases/download/v1.0.0/identity360-iga-demo.mp4">
    <img src="./docs/assets/thumbnails/identity360-demo-thumb.png" alt="Play Identity360 IGA Demo Video" width="80%" />
  </a>
</p>
<p align="center">
  <a href="https://github.com/KD-2004/Identity360/releases/download/v1.0.0/identity360-iga-demo.mp4">
    <img src="./docs/assets/thumbnails/identity360-preview.gif" alt="Identity360 Preview" width="68%" />
  </a>
</p>

- **Full IGA Walkthrough MP4 (`identity360-iga-demo.mp4` — `4m 09s`, `13.57 MB`, narrated `1920×1080`):** [**Play / Download from Release `v1.0.0`**](https://github.com/KD-2004/Identity360/releases/download/v1.0.0/identity360-iga-demo.mp4)
- **Recruiter Highlight MP4 (`identity360-highlight.mp4` — `53.5s`, `2.60 MB`, narrated):** [**Play / Download from Release `v1.0.0`**](https://github.com/KD-2004/Identity360/releases/download/v1.0.0/identity360-highlight.mp4)
- **Complete Ecosystem Video Gallery (All 4 Projects):** [**Watch on Master Repository (`KD-2004/IdentityForge`)**](https://github.com/KD-2004/IdentityForge#live-demonstration-videos)

---

## Complete Module Matrix (`I01`–`I25`)

| ID | Module | Verification Status | Implementation & Integrated Product |
| --- | --- | --- | --- |
| `I01` | HR management | Implemented and live verified | `hr-system/hr_service.py`, `POST/PATCH /api/employees`, 500+ seeded dataset |
| `I02` | Identity repository | Implemented and live verified | PostgreSQL `employees`/`identities` + Evolveum midPoint `UserType` |
| `I03` | Directory management | Implemented and live verified | Samba AD LDAPS (`:1636`) OUs, groups, `userAccountControl` |
| `I04` | Joiner management | Implemented and live verified | `JMLEngine.onboard_employee` -> midPoint + Samba AD + Keycloak SCIM + GLPI + Mailpit |
| `I05` | Mover management | Implemented and live verified | Department change recalculation removing stale permissions |
| `I06` | Leaver management | Implemented and live verified | `OU=Disabled`, UAC `514`, midPoint `disabled`, signed webhooks -> ZeroTrust & PAM |
| `I07` | Provisioning | Implemented and live verified | Multi-target connectors (`samba_ldap.py`, `midpoint_rest.py`, `keycloak_scim.py`) |
| `I08` | Deprovisioning | Implemented and live verified | Automated group/role/session revocation across downstream targets |
| `I09` | RBAC | Implemented and live verified | Role catalog + midPoint role assignments & inducements |
| `I10` | ABAC | Implemented and live verified | `object-template-employee.xml` attribute-driven mappings |
| `I11` | Birthright access | Implemented and live verified | `POL-001` & `role-birthright-employee.xml` |
| `I12` | Access catalog | Implemented and live verified | `/api/roles` catalog & UI **Roles & Policies** |
| `I13` | Self-service requests | Implemented and live verified | `POST /api/access-requests` |
| `I14` | Approval engine | Implemented and live verified | Dual manager + role-owner workflow (`POL-004`, `POL-007`) |
| `I15` | SoD policies | Implemented and live verified | `POL-003` & `policy-sod-payment.xml` hard-blocking conflicting Finance roles |
| `I16` | Access certification | Implemented and live verified | Native midPoint campaign (`certification-quarterly-finance.xml`) + UI review |
| `I17` | Reconciliation | Implemented and live verified | `ReconciliationEngine` + 120s scheduled directory drift check |
| `I18` | Orphaned accounts | Implemented and live verified | `POL-009` unowned AD account flagging |
| `I19` | Dormant accounts | Implemented and live verified | Inactive account flagging |
| `I20` | Temporary access | Implemented and live verified | `POL-005` contractor expiry + automated reclamation |
| `I21` | ITSM integration | Implemented and live verified | Live GLPI `11.0.14` REST v2 OAuth2 tickets (`glpi_rest.py`) |
| `I22` | SLA management | Implemented and live verified | Request SLA tracking and overdue escalation |
| `I23` | Failure management | Implemented and live verified | `POL-010` idempotency keys & retryable `provisioning_jobs` (`attempts=2` verified) |
| `I24` | Audit logging | Implemented and live verified | Correlated audit events & secret-redacted structured JSON logs |
| `I25` | Compliance reporting | Implemented and live verified | Lifecycle, SoD, orphan, review, failure & audit exports (`compliance_reporter.py`) |

---

## Architecture

```mermaid
flowchart LR
    HR["Synthetic HR Feed (500+ Employees)"] -->|Joiner / Mover / Leaver| API["Identity360 FastAPI (:8001)"]
    API -->|Evaluate Policies| SOD["SoD & Birthright Engine (POL-001..010)"]
    SOD -->|Allowed| APP["Multi-Stage Approval Engine"]
    SOD -->|Conflict e.g. SOD-001| BLK["Hard Block + Audit Event"]
    APP -->|Manager + Role Owner| PROV["Idempotent Provisioning Worker"]
    PROV -->|LDAPS :1636| AD["Samba AD DC (OUs & Groups)"]
    PROV -->|REST XML| MP["Evolveum midPoint 4.9.9"]
    PROV -->|REST v2 OAuth2| GLPI["GLPI 11 Tickets & Incidents"]
    PROV -->|SMTP :1025| MAIL["Mailpit Notifications"]
    PROV -->|SCIM 2.0 + HMAC Webhook| ZT["ZeroTrust IAM / Keycloak"]
    PROV -->|HMAC Webhook| PAM["PrivilegeGuard PAM"]
```

---

## Native Consoles & Screenshots

| Identity Inventory | Native Evolveum midPoint | GLPI Service Desk |
| --- | --- | --- |
| ![Identity Inventory](./docs/screenshots/02-iga-identity-inventory.png) | ![Native midPoint Users](./docs/screenshots/native-midpoint-users.png) | ![Native GLPI Tickets](./docs/screenshots/native-glpi-tickets.png) |

---

## Standalone & Integrated Installation

Identity360 uses shared schemas/datasets from the master [IdentityForge](https://github.com/KD-2004/IdentityForge) repository (`shared/`, `infrastructure/`).

```bash
git clone https://github.com/KD-2004/IdentityForge.git
cd IdentityForge
cp .env.example .env
# Start core + identity360 containers (Postgres, Samba AD, midPoint 4.9.9, GLPI 11, Mailpit)
docker compose --env-file .env -f infrastructure/docker/docker-compose.yml --profile core --profile identity360 up -d
python -m pip install -r requirements.lock.txt
python identity360/midpoint-config/import-objects.py
uvicorn app.main:app --app-dir identity360/backend --port 8001
npm --prefix identity360/frontend install && npm --prefix identity360/frontend run dev -- --port 3001
```

---

## API, Testing, Security & Limitations

- **OpenAPI Docs:** `http://127.0.0.1:8001/docs` (`POST /api/employees`, `/api/lifecycle/{joiner,mover,leaver}`, `/api/access-requests`, `/api/reconciliation/run`, `/api/provisioning-jobs/{id}/retry`).
- **Tests Verified:** `pytest -v` (`10/10` passed using isolated SQLite + stubs), `ruff` (`0` errors), `mypy` (`0` issues across 25 source files), Vite/TS build (`0` errors), and full live integration inside IdentityForge's 15-step E2E suite.
- **Security & Container Scan Transparency:** Python & npm audits found `0` CVEs; upstream images `evolveum/midpoint:4.9.9-alpine` (2 Critical, 25 High) and `glpi/glpi:11.0.14` (5 Critical, 321 High) carry upstream CVEs in Trivy scans — run exclusively on isolated local networks.
- **Guides:** [`PORTFOLIO_CASE_STUDY.md`](./PORTFOLIO_CASE_STUDY.md) · [`INTERVIEW_GUIDE.md`](./INTERVIEW_GUIDE.md) · [`KNOWN_LIMITATIONS.md`](./KNOWN_LIMITATIONS.md)

---

## Author

**Kaushal Dholakiya** · M.Sc. Cyber Security — Manipal University Jaipur · [github.com/KD-2004](https://github.com/KD-2004)
