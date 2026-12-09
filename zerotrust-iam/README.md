<p align="center">
  <img src="./docs/assets/banners/zerotrust-iam-banner.png" alt="ZeroTrust IAM Banner" width="100%" />
</p>

<p align="center">
  <img src="./docs/assets/logos/zerotrust-iam-logo.png" alt="ZeroTrust IAM Logo" width="90" />
</p>

<h1 align="center">ZeroTrust IAM — Enterprise SSO, MFA &amp; Identity Federation</h1>

<p align="center">
  <strong>Keycloak 26.8.2 · Samba AD LDAP · SAML 2.0 (Nextcloud) · OIDC (Grafana) · PKCE · WebAuthn · SCIM 2.0 · Fail-Closed OPA</strong>
</p>

<p align="center">
  <a href="./LICENSE"><img src="https://img.shields.io/badge/License-Apache%202.0-38BDF8.svg" alt="License: Apache 2.0"></a>
  <img src="https://img.shields.io/badge/Release-v1.0.0-0EA5E9.svg" alt="Release v1.0.0">
  <img src="https://img.shields.io/badge/Keycloak-26.8.2-4D4D4D.svg" alt="Keycloak 26.8.2">
  <img src="https://img.shields.io/badge/OPA-1.23.0-14B8A6.svg" alt="OPA 1.23.0">
  <img src="https://img.shields.io/badge/Nextcloud-SAML%202.0-0082C9.svg" alt="Nextcloud SAML">
  <img src="https://img.shields.io/badge/Grafana-OIDC-F46800.svg" alt="Grafana OIDC">
</p>

<p align="center">
  <a href="https://github.com/KD-2004/IdentityForge">IdentityForge Master</a> ·
  <a href="https://github.com/KD-2004/Identity360">Identity360</a> ·
  <a href="https://github.com/KD-2004/PrivilegeGuard">PrivilegeGuard</a> ·
  <a href="https://github.com/KD-2004/ZeroTrust-IAM/releases/tag/v1.0.0">Release v1.0.0 &amp; Demo Video</a>
</p>

---

<p align="center">
  <img src="./docs/screenshots/03-zt-portal-authenticated.png" alt="ZeroTrust IAM Authenticated Employee Portal" width="100%" />
</p>

---

## Executive Overview

**ZeroTrust IAM** is the authentication, federation, and policy-enforcement pillar of [IdentityForge](https://github.com/KD-2004/IdentityForge). It uses **Keycloak `26.8.2`** as the single authoritative Identity Provider federated to **Samba AD DC**, delivering cross-protocol SSO to **Nextcloud (`SAML 2.0`)**, **Grafana OSS (`OIDC`)**, and **Protected FastAPI Resources (`OAuth 2.0` + `OPA`)**.

- **Authentication vs Authorization vs Federation vs Provisioning:**
  - **Authentication:** Verifies identity + MFA (`browser-loa` custom Keycloak flow enforcing WebAuthn Passkeys / FreeOTP TOTP -> `acr="2"`).
  - **Federation:** Shares verified identity assertions across domains via **SAML 2.0** (Nextcloud) and **OIDC** (Grafana, Employee Portal).
  - **Authorization:** **Open Policy Agent `1.23.0`** evaluates user department, roles, `acr` MFA claim, and active status (`authz.rego`) with strict **fail-closed** enforcement (`403` if OPA is unreachable).
  - **Provisioning:** Keycloak `26.8.2` native **SCIM 2.0** (`/scim/v2/Users`) creates/deactivates identities automatically during JML events.

---

## Live Demonstration Video

<p align="center">
  <a href="https://github.com/KD-2004/ZeroTrust-IAM/releases/download/v1.0.0/zerotrust-iam-demo.mp4">
    <img src="./docs/assets/thumbnails/zerotrust-iam-demo-thumb.png" alt="Play ZeroTrust IAM Demo Video" width="80%" />
  </a>
</p>
<p align="center">
  <a href="https://github.com/KD-2004/ZeroTrust-IAM/releases/download/v1.0.0/zerotrust-iam-demo.mp4">
    <img src="./docs/assets/thumbnails/zerotrust-iam-preview.gif" alt="ZeroTrust IAM Preview" width="68%" />
  </a>
</p>

- **Full ZeroTrust IAM Walkthrough MP4 (`zerotrust-iam-demo.mp4` — `4m 13s`, `12.03 MB`, narrated `1920×1080`):** [**Play / Download from Release `v1.0.0`**](https://github.com/KD-2004/ZeroTrust-IAM/releases/download/v1.0.0/zerotrust-iam-demo.mp4)
- **Recruiter Highlight MP4 (`zerotrust-iam-highlight.mp4` — `57.1s`, `3.26 MB`, narrated):** [**Play / Download from Release `v1.0.0`**](https://github.com/KD-2004/ZeroTrust-IAM/releases/download/v1.0.0/zerotrust-iam-highlight.mp4)
- **Complete Ecosystem Video Gallery (All 4 Projects):** [**Watch on Master Repository (`KD-2004/IdentityForge`)**](https://github.com/KD-2004/IdentityForge#live-demonstration-videos)

---

## Complete Module Matrix (`Z01`–`Z25`)

| ID | Module | Verification Status | Implementation & Integrated Product |
| --- | --- | --- | --- |
| `Z01` | Identity provider | Implemented and live verified | Authoritative Keycloak `26.8.2` (`nexora` realm); local `/api/auth/login` removed |
| `Z02` | Directory federation | Implemented and live verified | Keycloak LDAP User Federation linked to `if-samba-ad` |
| `Z03` | SSO | Implemented and live verified | Zero-prompt Chromium SSO across Portal, Grafana OIDC & Nextcloud SAML |
| `Z04` | Single Logout | Implemented and live verified | Keycloak SLO + `/users/{id}/logout` |
| `Z05` | SAML integration | Implemented and live verified | Nextcloud `31.0.14` SAML 2.0 POST (`role_list single=true`) |
| `Z06` | OIDC integration | Implemented and live verified | Grafana OSS `11.4.0` OIDC browser SSO |
| `Z07` | OAuth authorization | Implemented and live verified | Public PKCE `S256` + Protected Finance/HR APIs |
| `Z08` | JWT validation | Implemented and live verified | Live JWKS RS256 (`iss`, `aud`, `exp`, MFA claim, JTI denylist) |
| `Z09` | MFA | Implemented and live verified | FreeOTP TOTP + `browser-loa` ACR 2 policy |
| `Z10` | Passwordless login | Implemented and live verified | WebAuthn Passkey login verified live (`acr="2"`) |
| `Z11` | Password management | Implemented and live verified | Keycloak & Samba AD password policies (`RB-10`) |
| `Z12` | Account lockout | Implemented and live verified | Disabled account login denial verified in browser & API |
| `Z13` | Role mapping | Implemented and live verified | Samba AD groups -> Keycloak realm roles -> RP claims |
| `Z14` | Identity brokering | **Partially implemented** | Keycloak brokers Samba AD -> SAML/OIDC RPs; no 2nd external IdP deployed |
| `Z15` | Session management | Implemented and live verified | Pinned `accessTokenLifespan=300s` + `/api/admin/overview` telemetry |
| `Z16` | Session revocation | Implemented and live verified | Keycloak logout + PostgreSQL JTI cutoff (`401` immediate block) |
| `Z17` | SCIM provisioning | Implemented and live verified | Native Keycloak `/realms/nexora/scim/v2/Users` live CRUD + `active=false` |
| `Z18` | Service identities | Implemented and live verified | `automation-service` OAuth2 `client_credentials` + audience mappers |
| `Z19` | Policy enforcement | Implemented and live verified | OPA `1.23.0-static` (`4/4` tests) + **fail-closed `403`** on container pause |
| `Z20` | Application catalog | Implemented and live verified | Approved employee apps rendered dynamically |
| `Z21` | Certificate management | Implemented and live verified | Local Nexora Root CA + NGINX TLS + Keycloak JWKS |
| `Z22` | Authentication monitoring | Implemented and live verified | Live Keycloak events + ZeroTrust `auth_events` |
| `Z23` | Incident management | Implemented and live verified | Anomaly & offboarding integration with GLPI |
| `Z24` | Security reporting | Implemented and live verified | `mfa-enrollment.json` compliance export |
| `Z25` | Troubleshooting console | Implemented and live verified | Operational Console tab + `RB-08`/`RB-09`/`RB-10` |

---

## Architecture & Native SSO Gallery

```mermaid
flowchart LR
    USER["Employee / WebAuthn / TOTP"] -->|OIDC + PKCE S256 + browser-loa ACR 2| PORTAL["Employee Portal (:3002)"]
    PORTAL --> KC["Keycloak 26.8.2 (IdP + SCIM 2.0)"]
    KC -->|LDAP Federation| AD["Samba AD DC"]
    KC -->|SAML 2.0 POST| NC["Nextcloud 31 (:8084)"]
    KC -->|OIDC| GRAF["Grafana OSS (:3030)"]
    PORTAL -->|RS256 JWT| BIZ["ZeroTrust Protected API (:8002)"]
    BIZ --> OPA["Open Policy Agent (:8181) — Fail-Closed"]
```

| Keycloak `nexora` Realm | Grafana OIDC SSO | Nextcloud SAML 2.0 SSO |
| --- | --- | --- |
| ![Keycloak](./docs/screenshots/native-keycloak-realm.png) | ![Grafana SSO](./docs/screenshots/native-grafana-oidc-sso.png) | ![Nextcloud SSO](./docs/screenshots/native-nextcloud-saml-sso.png) |

---

## Installation, Testing & Known Limitations

- **Setup:** Deploy `--profile core --profile zerotrust` from [IdentityForge](https://github.com/KD-2004/IdentityForge), run `uvicorn app.main:app --app-dir zerotrust-iam/backend --port 8002`, and `npm --prefix zerotrust-iam/frontend run dev -- --port 3002`.
- **Tests:** `pytest -v` (`4/4` passed in isolated SQLite), OPA `4/4 PASS`, `ruff` (`0` errors), `mypy` (`0` issues across 14 files), and live Nextcloud/Grafana/WebAuthn/OPA pause verification.
- **Security & Limitations:** `Z14` multi-IdP brokering is **partially implemented**. `nextcloud:31.0.14-apache` carries 53 Critical / 1,776 High upstream Trivy findings (`keycloak:26.8.2`: 0 Critical / 2 High; `opa:1.23.0-static`: 0 Critical / 0 High) — run strictly on isolated local networks.
- **Guides:** [`PORTFOLIO_CASE_STUDY.md`](./PORTFOLIO_CASE_STUDY.md) · [`INTERVIEW_GUIDE.md`](./INTERVIEW_GUIDE.md) · [`docs/token-revocation-behavior.md`](./docs/token-revocation-behavior.md)

---

## Author

**Kaushal Dholakiya** · M.Sc. Cyber Security — Manipal University Jaipur · [github.com/KD-2004](https://github.com/KD-2004)
