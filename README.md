<p align="center">
  <img src="./docs/assets/banners/identityforge-banner.png" alt="IdentityForge Enterprise IAM Banner" width="100%" />
</p>

<p align="center">
  <img src="./docs/assets/logos/identityforge-logo.png" alt="IdentityForge Logo" width="96" />
</p>

<h1 align="center">IdentityForge — Enterprise IAM Portfolio Laboratory</h1>

<p align="center">
  <strong>Self-Hosted Enterprise Identity Governance, Zero Trust Federation, Privileged Access Management &amp; Security Monitoring for Nexora Technologies</strong>
</p>

<p align="center">
  <a href="./LICENSE"><img src="https://img.shields.io/badge/License-Apache%202.0-14B8A6.svg" alt="License: Apache 2.0"></a>
  <img src="https://img.shields.io/badge/Release-v1.0.0-0EA5E9.svg" alt="Release v1.0.0">
  <img src="https://img.shields.io/badge/Budget-%E2%82%B90%20FOSS-10B981.svg" alt="Zero Budget FOSS">
  <img src="https://img.shields.io/badge/Python-3.12-3776AB.svg" alt="Python 3.12">
  <img src="https://img.shields.io/badge/React-18%20%2B%20TypeScript-38BDF8.svg" alt="React 18 TypeScript">
  <img src="https://img.shields.io/badge/Keycloak-26.8.2-4D4D4D.svg" alt="Keycloak 26.8.2">
  <img src="https://img.shields.io/badge/midPoint-4.9.9-0F766E.svg" alt="Evolveum midPoint 4.9.9">
  <img src="https://img.shields.io/badge/OpenBao-2.1.0-0284C7.svg" alt="OpenBao 2.1.0">
  <img src="https://img.shields.io/badge/Wazuh-4.10.5-1D4ED8.svg" alt="Wazuh 4.10.5">
</p>

<p align="center">
  <a href="https://github.com/KD-2004/IdentityForge">Master Repository</a> ·
  <a href="https://github.com/KD-2004/Identity360">Identity360 (IGA)</a> ·
  <a href="https://github.com/KD-2004/ZeroTrust-IAM">ZeroTrust IAM (SSO/MFA)</a> ·
  <a href="https://github.com/KD-2004/PrivilegeGuard">PrivilegeGuard (PAM)</a> ·
  <a href="https://github.com/KD-2004/IdentityForge/releases/tag/v1.0.0">Release v1.0.0 &amp; Demo Videos</a>
</p>

---

<p align="center">
  <img src="./docs/screenshots/master/01-master-dashboard.png" alt="IdentityForge Master Console Dashboard showing live 507 identities, 10 connected systems, and platform health" width="100%" />
</p>

---

## Executive Overview

**IdentityForge** is a modular, independently deployable yet fully interconnected enterprise Identity & Access Management (IAM) laboratory simulating **Nexora Technologies** (`500+` synthetic employees across `IT`, `Finance`, `HR`, `Sales`, and `Operations`).

- **Enterprise Problem Solved:** Organizations struggle with fragmented identity silos where HR onboarding, Active Directory provisioning, SaaS Single Sign-On, Privileged Access Management, and SIEM security alerting fail to synchronize — leaving orphaned accounts, privilege creep, and lingering sessions after termination.
- **Who Uses It:** IAM Engineers, Identity Governance Specialists, SOC Analysts, Security Architects, and Technical Recruiters evaluating end-to-end operational IAM skills.
- **Why It Differs from Basic Auth Demos:** Rather than mocking login screens, IdentityForge integrates **24 live enterprise containers** — **Evolveum midPoint `4.9.9`**, **Samba AD DC**, **GLPI `11.0.14`**, **Keycloak `26.8.2`**, **Open Policy Agent `1.23.0`**, **Nextcloud `31.0.14`**, **Grafana OSS `11.4.0`**, **JumpServer CE `v4.10.22`**, **OpenBao `2.1.0`**, and **Wazuh `4.10.5`** — orchestrated through FastAPI microservices and React/TypeScript consoles.

---

## Ecosystem Pillars & Career Path Alignment

| Project | Domain | Main Technologies | Ideal IAM Career Focus | Repository |
| --- | --- | --- | --- | --- |
| **Identity360** | Identity Governance & Administration (IGA) | midPoint `4.9.9`, Samba AD, GLPI `11.0.14`, Mailpit, FastAPI, React | IGA Engineer, SailPoint/Saviynt Analyst, IAM Lifecycle Operations | [KD-2004/Identity360](https://github.com/KD-2004/Identity360) |
| **ZeroTrust IAM** | Enterprise Authentication & Federation | Keycloak `26.8.2`, Samba LDAP, OPA, SAML 2.0, OIDC, PKCE, WebAuthn, SCIM | Identity Federation Engineer, Entra ID / Okta / Ping Administrator | [KD-2004/ZeroTrust-IAM](https://github.com/KD-2004/ZeroTrust-IAM) |
| **PrivilegeGuard** | Privileged Access Management & Identity Security | JumpServer CE `v4.10.22`, OpenBao `2.1.0`, Wazuh `4.10.5`, GLPI, PostgreSQL | PAM Engineer (CyberArk / BeyondTrust / Delinea concepts), SecOps | [KD-2004/PrivilegeGuard](https://github.com/KD-2004/PrivilegeGuard) |

---

## Key Verified Metrics

| Metric Category | Scope | Verified Value |
| --- | --- | --- |
| **Synthetic Organization** | Ecosystem-wide | **500+** synthetic identities across **5** departments (`IT`, `Finance`, `HR`, `Sales`, `Operations`) |
| **Live Infrastructure** | Integrated `full` profile | **24** running Docker containers + **4** FastAPI services + **4** React/TypeScript web consoles |
| **Connected Integrations** | Aggregated Master Health | **10** verified live system integrations |
| **Capability Coverage** | **75** specified modules (`I01–I25`, `Z01–Z25`, `P01–P25`) | **73** live-verified · **1** partial (`Z14`) · **1** free-edition boundary (`P13` DB TCP video) |
| **Operational Readiness** | Docs & Recovery | **18** incident runbooks · **9** compliance reports · **5** isolated DB restoration tests (`100%` parity) |
| **Security & Quality** | Code & Images | **0** `ruff`/`mypy` errors · **0** Python/npm CVEs · **19** Trivy-scanned container images (`₹0` licensing) |

---

## Live Demonstration Videos

**All 4 Projects · Narrated `1920×1080` Full Walkthroughs & ~60s Recruiter Highlights** — All **8** videos are recorded live against running containers (`1920×1080` H.264, `44.1 kHz` AAC English voiceover + synchronized captions, zero exposed secrets) and hosted on each repository's official `v1.0.0` Release CDN alongside the animated GIF previews below. *(Click any video card, preview GIF, or link below to open the narrated MP4 directly.)*

### 1. Ecosystem Hero Walkthrough — IdentityForge (`6m 28s` + `61s` Highlight)

<p align="center">
  <a href="https://github.com/KD-2004/IdentityForge/releases/download/v1.0.0/identityforge-enterprise-demo.mp4">
    <img src="./docs/assets/thumbnails/identityforge-demo-thumb.png" alt="Play IdentityForge Complete 15-Scene Enterprise Demonstration Video" width="84%" />
  </a>
</p>

<p align="center">
  <a href="https://github.com/KD-2004/IdentityForge/releases/download/v1.0.0/identityforge-enterprise-demo.mp4">
    <img src="./docs/assets/thumbnails/identityforge-preview.gif" alt="IdentityForge Live Walkthrough Preview GIF" width="72%" />
  </a>
</p>

<p align="center">
  <a href="https://github.com/KD-2004/IdentityForge/releases/download/v1.0.0/identityforge-enterprise-demo.mp4"><strong>▶ Full Enterprise Demo (<code>6m 28s</code> · <code>17.92 MB</code>)</strong></a> ·
  <a href="https://github.com/KD-2004/IdentityForge/releases/download/v1.0.0/identityforge-highlight.mp4"><strong>⚡ Recruiter Highlight (<code>61.0s</code> · <code>2.74 MB</code>)</strong></a> ·
  <a href="https://github.com/KD-2004/IdentityForge/releases/tag/v1.0.0">All Release Assets</a>
</p>

### 2. All-Project Narrated Video Gallery (`4` Full Walkthroughs + `4` 60s Highlights)

<table>
  <tr>
    <td width="50%" align="center" valign="top">
      <strong>IdentityForge — Master Enterprise Ecosystem</strong><br/>
      <em>15 live scenes: Joiner → Keycloak SSO → PAM → Wazuh → Leaver</em><br/><br/>
      <a href="https://github.com/KD-2004/IdentityForge/releases/download/v1.0.0/identityforge-enterprise-demo.mp4">
        <img src="./docs/assets/thumbnails/identityforge-demo-thumb.png" alt="IdentityForge Enterprise Walkthrough" width="96%" />
      </a><br/>
      <a href="https://github.com/KD-2004/IdentityForge/releases/download/v1.0.0/identityforge-enterprise-demo.mp4"><strong>▶ Full Demo (6m 28s · 17.92 MB)</strong></a> ·
      <a href="https://github.com/KD-2004/IdentityForge/releases/download/v1.0.0/identityforge-highlight.mp4"><strong>⚡ 61s Highlight (2.74 MB)</strong></a>
    </td>
    <td width="50%" align="center" valign="top">
      <strong>Identity360 — Enterprise IGA &amp; Lifecycle</strong><br/>
      <em>11 live scenes: JML, SoD blocking, midPoint, Reconciliation, GLPI</em><br/><br/>
      <a href="https://github.com/KD-2004/Identity360/releases/download/v1.0.0/identity360-iga-demo.mp4">
        <img src="./docs/assets/thumbnails/identity360-demo-thumb.png" alt="Identity360 IGA Walkthrough" width="96%" />
      </a><br/>
      <a href="https://github.com/KD-2004/Identity360/releases/download/v1.0.0/identity360-iga-demo.mp4"><strong>▶ Full Demo (4m 09s · 13.57 MB)</strong></a> ·
      <a href="https://github.com/KD-2004/Identity360/releases/download/v1.0.0/identity360-highlight.mp4"><strong>⚡ 53.5s Highlight (2.60 MB)</strong></a>
    </td>
  </tr>
  <tr>
    <td width="50%" align="center" valign="top">
      <a href="https://github.com/KD-2004/IdentityForge/releases/download/v1.0.0/identityforge-enterprise-demo.mp4">
        <img src="./docs/assets/thumbnails/identityforge-preview.gif" alt="IdentityForge Animated Preview" width="92%" />
      </a>
    </td>
    <td width="50%" align="center" valign="top">
      <a href="https://github.com/KD-2004/Identity360/releases/download/v1.0.0/identity360-iga-demo.mp4">
        <img src="./docs/assets/thumbnails/identity360-preview.gif" alt="Identity360 Animated Preview" width="92%" />
      </a>
    </td>
  </tr>
  <tr>
    <td width="50%" align="center" valign="top">
      <strong>ZeroTrust IAM — Enterprise SSO, MFA &amp; ABAC</strong><br/>
      <em>10 live scenes: Keycloak PKCE, Nextcloud SAML, Grafana OIDC, OPA</em><br/><br/>
      <a href="https://github.com/KD-2004/ZeroTrust-IAM/releases/download/v1.0.0/zerotrust-iam-demo.mp4">
        <img src="./docs/assets/thumbnails/zerotrust-iam-demo-thumb.png" alt="ZeroTrust IAM Walkthrough" width="96%" />
      </a><br/>
      <a href="https://github.com/KD-2004/ZeroTrust-IAM/releases/download/v1.0.0/zerotrust-iam-demo.mp4"><strong>▶ Full Demo (4m 13s · 12.03 MB)</strong></a> ·
      <a href="https://github.com/KD-2004/ZeroTrust-IAM/releases/download/v1.0.0/zerotrust-iam-highlight.mp4"><strong>⚡ 57.1s Highlight (3.26 MB)</strong></a>
    </td>
    <td width="50%" align="center" valign="top">
      <strong>PrivilegeGuard — PAM, OpenBao &amp; Wazuh SIEM</strong><br/>
      <em>11 live scenes: GLPI JIT, JumpServer SSH replay, OpenBao leases, Wazuh</em><br/><br/>
      <a href="https://github.com/KD-2004/PrivilegeGuard/releases/download/v1.0.0/privilegeguard-pam-demo.mp4">
        <img src="./docs/assets/thumbnails/privilegeguard-demo-thumb.png" alt="PrivilegeGuard PAM Walkthrough" width="96%" />
      </a><br/>
      <a href="https://github.com/KD-2004/PrivilegeGuard/releases/download/v1.0.0/privilegeguard-pam-demo.mp4"><strong>▶ Full Demo (4m 14s · 12.68 MB)</strong></a> ·
      <a href="https://github.com/KD-2004/PrivilegeGuard/releases/download/v1.0.0/privilegeguard-highlight.mp4"><strong>⚡ 54.0s Highlight (2.90 MB)</strong></a>
    </td>
  </tr>
  <tr>
    <td width="50%" align="center" valign="top">
      <a href="https://github.com/KD-2004/ZeroTrust-IAM/releases/download/v1.0.0/zerotrust-iam-demo.mp4">
        <img src="./docs/assets/thumbnails/zerotrust-iam-preview.gif" alt="ZeroTrust IAM Animated Preview" width="92%" />
      </a>
    </td>
    <td width="50%" align="center" valign="top">
      <a href="https://github.com/KD-2004/PrivilegeGuard/releases/download/v1.0.0/privilegeguard-pam-demo.mp4">
        <img src="./docs/assets/thumbnails/privilegeguard-preview.gif" alt="PrivilegeGuard Animated Preview" width="92%" />
      </a>
    </td>
  </tr>
</table>

<details>
<summary>Complete 8-Video Technical Matrix (Resolution, Voiceover Audio, File Sizes &amp; Direct Links)</summary>

| Repository | Video Asset | Type | Duration | File Size | Streams / Audio | Direct Link |
| --- | --- | --- | ---: | ---: | --- | --- |
| [`IdentityForge`](https://github.com/KD-2004/IdentityForge) | `identityforge-enterprise-demo.mp4` | Full Walkthrough (15 scenes) | `6m 28s` (`388.0s`) | `17.92 MB` | `1920×1080` H.264 + `44.1 kHz` AAC | [Watch / Download](https://github.com/KD-2004/IdentityForge/releases/download/v1.0.0/identityforge-enterprise-demo.mp4) |
| [`IdentityForge`](https://github.com/KD-2004/IdentityForge) | `identityforge-highlight.mp4` | Recruiter Highlight (3 scenes) | `61.0s` | `2.74 MB` | `1920×1080` H.264 + `44.1 kHz` AAC | [Watch / Download](https://github.com/KD-2004/IdentityForge/releases/download/v1.0.0/identityforge-highlight.mp4) |
| [`Identity360`](https://github.com/KD-2004/Identity360) | `identity360-iga-demo.mp4` | Full Walkthrough (11 scenes) | `4m 09s` (`248.9s`) | `13.57 MB` | `1920×1080` H.264 + `44.1 kHz` AAC | [Watch / Download](https://github.com/KD-2004/Identity360/releases/download/v1.0.0/identity360-iga-demo.mp4) |
| [`Identity360`](https://github.com/KD-2004/Identity360) | `identity360-highlight.mp4` | Recruiter Highlight (3 scenes) | `53.5s` | `2.60 MB` | `1920×1080` H.264 + `44.1 kHz` AAC | [Watch / Download](https://github.com/KD-2004/Identity360/releases/download/v1.0.0/identity360-highlight.mp4) |
| [`ZeroTrust-IAM`](https://github.com/KD-2004/ZeroTrust-IAM) | `zerotrust-iam-demo.mp4` | Full Walkthrough (10 scenes) | `4m 13s` (`253.4s`) | `12.03 MB` | `1920×1080` H.264 + `44.1 kHz` AAC | [Watch / Download](https://github.com/KD-2004/ZeroTrust-IAM/releases/download/v1.0.0/zerotrust-iam-demo.mp4) |
| [`ZeroTrust-IAM`](https://github.com/KD-2004/ZeroTrust-IAM) | `zerotrust-iam-highlight.mp4` | Recruiter Highlight (3 scenes) | `57.1s` | `3.26 MB` | `1920×1080` H.264 + `44.1 kHz` AAC | [Watch / Download](https://github.com/KD-2004/ZeroTrust-IAM/releases/download/v1.0.0/zerotrust-iam-highlight.mp4) |
| [`PrivilegeGuard`](https://github.com/KD-2004/PrivilegeGuard) | `privilegeguard-pam-demo.mp4` | Full Walkthrough (11 scenes) | `4m 14s` (`254.2s`) | `12.68 MB` | `1920×1080` H.264 + `44.1 kHz` AAC | [Watch / Download](https://github.com/KD-2004/PrivilegeGuard/releases/download/v1.0.0/privilegeguard-pam-demo.mp4) |
| [`PrivilegeGuard`](https://github.com/KD-2004/PrivilegeGuard) | `privilegeguard-highlight.mp4` | Recruiter Highlight (3 scenes) | `54.0s` | `2.90 MB` | `1920×1080` H.264 + `44.1 kHz` AAC | [Watch / Download](https://github.com/KD-2004/PrivilegeGuard/releases/download/v1.0.0/privilegeguard-highlight.mp4) |

</details>

---

## Enterprise Architecture & 15-Step Lifecycle

### System Architecture (`nexora.test` / `corp.nexora.test`)

```mermaid
flowchart TB
    subgraph Users["Nexora Technologies (500+ Synthetic Employees)"]
        EMP["Employees & Managers"]
        ENG["IT / SRE Engineers"]
        AUD["Auditors & Security Ops"]
    end

    subgraph Gateway["Edge & PKI (nexora.test)"]
        DNS["CoreDNS (172.28.0.10)"]
        NGX["NGINX TLS Proxy (Nexora Root CA)"]
    end

    subgraph P1["Project 1 — Identity360 (IGA)"]
        HR["Synthetic HR Feed"]
        MP["Evolveum midPoint 4.9.9"]
        IGA_API["Identity360 FastAPI (:8001)"]
        IGA_UI["Identity360 Console (:3001)"]
        GLPI["GLPI 11.0.14 ITSM (:8082)"]
        MAIL["Mailpit SMTP (:1025/:8025)"]
    end

    subgraph Directory["Core Identity & Data Plane"]
        AD["Samba AD DC (corp.nexora.test)"]
        PG["PostgreSQL 16 (identityforge / midpoint / keycloak)"]
    end

    subgraph P2["Project 2 — ZeroTrust IAM"]
        KC["Keycloak 26.8.2 (OIDC/SAML/SCIM)"]
        OPA["Open Policy Agent 1.23.0 (:8181)"]
        ZT_API["ZeroTrust API (:8002)"]
        ZT_UI["Employee Portal (:3002)"]
        NC["Nextcloud 31 (SAML 2.0)"]
        GRAF["Grafana OSS 11.4 (OIDC)"]
    end

    subgraph P3["Project 3 — PrivilegeGuard (PAM)"]
        JMS["JumpServer CE v4.10.22 (:8083/:2222)"]
        BAO["OpenBao 2.1.0 (:8200)"]
        WAZ["Wazuh 4.10.5 (Manager/Indexer/Dashboard)"]
        PAM_API["PrivilegeGuard API (:8003)"]
        PAM_UI["PrivilegeGuard Console (:3003)"]
        ASSETS["4 Ubuntu SSH Servers + Finance/HR PostgreSQL"]
    end

    subgraph Master["Unified Enterprise Console"]
        M_API["Master Aggregator API (:8000)"]
        M_UI["Master Dashboard (:3000)"]
    end

    EMP & ENG & AUD --> NGX
    NGX --> M_UI & IGA_UI & ZT_UI & PAM_UI
    HR --> IGA_API --> MP & AD & GLPI & MAIL
    IGA_API -->|SCIM 2.0 + HMAC Offboard| ZT_API
    IGA_API -->|HMAC Offboard| PAM_API
    KC -->|LDAP Federation| AD
    ZT_API --> KC & OPA
    KC -->|SAML 2.0| NC
    KC -->|OIDC| GRAF
    PAM_API --> BAO & JMS & WAZ & GLPI
    BAO -->|Dynamic DB Roles| ASSETS
    JMS -->|Brokered KoKo SSH| ASSETS
    M_API --> IGA_API & ZT_API & PAM_API
```

### 15-Step Integrated Employee Lifecycle (Verified End-to-End)

```mermaid
sequenceDiagram
    autonumber
    participant HR as HR System
    participant IGA as Identity360
    participant MP as midPoint 4.9.9
    participant AD as Samba AD DC
    participant ZT as Keycloak / ZeroTrust
    participant PAM as PrivilegeGuard
    participant BAO as OpenBao
    participant JMS as JumpServer CE

    HR->>IGA: 1. Onboard Joiner (Finance Accountant)
    IGA->>MP: 2. Create UserType + Evaluate Role/SoD Policies
    IGA->>AD: 3. Provision OU=Finance, UAC=512 + Mailpit Welcome
    IGA->>ZT: 4. SCIM 2.0 Create User (active=true)
    HR->>ZT: 5. WebAuthn Passkey / TOTP Login (browser-loa ACR=2)
    ZT-->>HR: 6. Access Finance Ledger (OPA ALLOW) + Grafana OIDC + Nextcloud SAML
    HR->>PAM: 7. Submit GLPI Request + Timeline/Validation Approval
    PAM->>JMS: 8. Provision Time-Limited Asset Permission
    HR->>JMS: 9-10. Broker Recorded KoKo SSH Session (asciicast)
    PAM->>BAO: 11. Issue Ephemeral v-token-* Finance DB Role
    BAO-->>HR: 12. Read-Only SELECT OK, CREATE DENIED -> Revoke Role
    HR->>IGA: 13. Terminate Employee (Leaver)
    IGA->>AD: 14. Disable AD (UAC=514, OU=Disabled) + Disable midPoint
    IGA->>ZT: 14b. Disable Keycloak + SLO + SCIM active=false (401)
    IGA->>PAM: 14c. Kill Active SSH + Drop OpenBao Leases + Wazuh Rule 100101 -> GLPI Incident
    IGA->>PAM: 15. Export 9 Consolidated Audit & Compliance Reports
```

---

## Technology Stack

| Layer | Technologies Used | Role |
| --- | --- | --- |
| **IGA & ITSM** | Evolveum midPoint `4.9.9-alpine`, GLPI `11.0.14`, Mailpit `v1.21` | Authoritative role/SoD/certification state, ticketing & TicketValidation, SMTP capture |
| **Directory Services** | Samba AD DC (Ubuntu `24.04` LDAPS `:1636`) | Corporate domain (`corp.nexora.test`), OUs, groups, Kerberos/LDAP auth |
| **Authentication & Federation** | Keycloak `26.8.2`, Open Policy Agent `1.23.0-static`, Nextcloud `31.0.14`, Grafana `11.4.0` | IdP, WebAuthn/TOTP (`browser-loa`), SAML 2.0, OIDC/PKCE, SCIM 2.0, fail-closed ABAC |
| **PAM & Secrets** | JumpServer CE `v4.10.22`, OpenBao `2.1.0`, 4 Ubuntu SSH servers | KoKo SSH bastion & asciicast recording, KV v2 rotation, dynamic PG roles |
| **Security Monitoring** | Wazuh `4.10.5` (Manager, Indexer, Dashboard) | JSON Rule `100101` alerting, OpenSearch indexing, GLPI webhook escalation |
| **Custom APIs & UIs** | Python `3.12`, FastAPI `0.166`, SQLAlchemy `2.1`, React `18`, TypeScript `5.6`, Tailwind `4` | Orchestration bridges, unified Master Gateway, 4 operator/employee web consoles |
| **Databases & Edge** | PostgreSQL `16-alpine`, MariaDB `10.11`, Redis `7-alpine`, NGINX `1.27`, CoreDNS `1.12` | Persistent state, TLS proxy (`Nexora Root CA`), `.nexora.test` DNS |
| **Testing & Scanning** | `pytest`, Playwright, `ruff`, `mypy`, `pip-audit`, `npm audit`, Trivy `0.58.2` | Acceptance & live E2E tests, static analysis, SBOM & container vulnerability scans |

---

## Installation, Usage & API Documentation

- **Complete Setup Guide:** [`INSTALLATION.md`](./INSTALLATION.md) (hardware sizing, Docker Compose profiles `core`..`full`, `.env` configuration, certificate generation, seeding, and startup)
- **User & Operator Guide:** [`USER_GUIDE.md`](./USER_GUIDE.md) · **Admin Guide:** [`ADMIN_GUIDE.md`](./ADMIN_GUIDE.md)
- **API & Integration Contracts:** [`API_REFERENCE.md`](./API_REFERENCE.md) (OpenAPI Swagger UIs on `:8000`–`:8003/docs`, RBAC JWT requirements, HMAC webhook signing)

<details>
<summary>Quick Start Commands (Local Lab Deployment)</summary>

```powershell
git clone https://github.com/KD-2004/IdentityForge.git
cd IdentityForge
copy .env.example .env
powershell -ExecutionPolicy Bypass -File .\infrastructure\certificates\generate-ca.ps1
powershell -ExecutionPolicy Bypass -File .\deployment\deploy.ps1 -Profile full
docker exec if-openbao sh /openbao/bootstrap-openbao.sh
powershell -ExecutionPolicy Bypass -File .\deployment\start-apps.ps1
```

</details>

---

## Testing & Verification Summary

Full command outputs and evidence live in [`TESTING.md`](./TESTING.md) and [`reports/IDENTITYFORGE_IMPLEMENTATION_REPORT.md`](./reports/IDENTITYFORGE_IMPLEMENTATION_REPORT.md).

- **Isolated Acceptance Suites (`pytest` — mocked connectors/SQLite):** Identity360 `10 passed`, ZeroTrust IAM `4 passed`, PrivilegeGuard `3 passed`.
- **OPA Policy Suite (`docker exec if-opa /opa test /policies -v`):** `4/4 PASS`.
- **Static Quality & Builds:** `ruff` (`0` errors), `mypy` (`0` issues across 52 backend files), `4/4` Vite + TypeScript builds (`0` errors).
- **Live Browser & Cross-Platform Suites:** Playwright UI suite [`test_dashboards.py`](./integration-tests/e2e/test_dashboards.py) (`0` page errors across `:3000`–`:3003`), live PrivilegeGuard PAM suite (`verify_step3_live_pam.py`), and the 15-step [`test_live_e2e_journey.py`](./integration-tests/test_live_e2e_journey.py) all exited `0` against running containers.
- **Backup & Restore Parity:** Isolated 5-database restoration verified `100%` row-count parity ([`BACKUP_AND_RECOVERY_REPORT.md`](./reports/BACKUP_AND_RECOVERY_REPORT.md)).

---

## Security Considerations & Known Limitations

- **Secret Hygiene:** `.env` files, private TLS keys (`*.key`, `*.pem`), database backups, and recordings are strictly excluded via `.gitignore`; verified with [`deployment/sbom_and_audit.py`](./deployment/sbom_and_audit.py) (`secret_scan_clean=True`).
- **Dependency & Container Vulnerability Summary:**
  - `pip-audit --desc` (`84` Python packages) and `npm audit` (`4` frontends) reported **`0` vulnerabilities** at release time.
  - Offline **Trivy (`aquasec/trivy:0.58.2`)** scans across all **19 unique container images** identified **136 Critical** and **3,567 High** findings concentrated in third-party upstream base images (primarily `nextcloud:31.0.14-apache` and `jumpserver/jms_all:v4.10.22`), while `openpolicyagent/opa:1.23.0-static` had `0` Critical / `0` High and custom builds had `0` Critical / `2` High ([`DEPENDENCY_AND_LICENSE_INVENTORY.md`](./reports/DEPENDENCY_AND_LICENSE_INVENTORY.md)). Because of these unresolved upstream image CVEs, keep IdentityForge isolated on local/private networks only.
- **Documented Limitations ([`KNOWN_LIMITATIONS.md`](./KNOWN_LIMITATIONS.md)):**
  - `Z14` external multi-IdP brokering is **partially implemented**.
  - Direct PostgreSQL TCP video recording (`P13`) is **unsupported by JumpServer Community Edition** and is audited instead via SQL and OpenBao credential lease metadata.
  - IdentityForge is an educational enterprise laboratory; commercial concepts transfer to SailPoint, CyberArk, or Microsoft Entra ID without implying direct experience with those proprietary vendors.

---

## Documentation Index

- **Architecture & Sequence Diagrams:** [`ARCHITECTURE.md`](./ARCHITECTURE.md) · [`documentation/architecture/`](./documentation/architecture/)
- **Case Study & Interview Prep:** [`PORTFOLIO_CASE_STUDY.md`](./PORTFOLIO_CASE_STUDY.md) · [`INTERVIEW_GUIDE.md`](./INTERVIEW_GUIDE.md) · [`IAM_PORTFOLIO_SUMMARY.md`](./IAM_PORTFOLIO_SUMMARY.md)
- **Operational Runbooks (`18` Scenarios):** [`documentation/runbooks/`](./documentation/runbooks/)
- **Compliance & Limitations:** [`documentation/compliance/compliance-framework-mapping.md`](./documentation/compliance/compliance-framework-mapping.md) · [`KNOWN_LIMITATIONS.md`](./KNOWN_LIMITATIONS.md) · [`SECURITY.md`](./SECURITY.md) · [`THIRD_PARTY_NOTICES.md`](./THIRD_PARTY_NOTICES.md)
- **Reports & Evidence:** [`IDENTITYFORGE_IMPLEMENTATION_REPORT.md`](./reports/IDENTITYFORGE_IMPLEMENTATION_REPORT.md) · [`RESOURCE_CONSUMPTION_REPORT.md`](./reports/RESOURCE_CONSUMPTION_REPORT.md) · [`BACKUP_AND_RECOVERY_REPORT.md`](./reports/BACKUP_AND_RECOVERY_REPORT.md)
- **Screenshots (`1920x1080`):** [`docs/screenshots/`](./docs/screenshots/)

---

## Author

**Kaushal Dholakiya**  
M.Sc. Cyber Security — Manipal University Jaipur  
GitHub: [https://github.com/KD-2004](https://github.com/KD-2004)

*IdentityForge is an educational enterprise IAM portfolio laboratory focused on identity governance, access management, privileged access, and identity security.*
