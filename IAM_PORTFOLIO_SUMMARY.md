# IAM Portfolio Summary — Kaushal Dholakiya

**Author:** Kaushal Dholakiya · M.Sc. Cyber Security, Manipal University Jaipur  
**GitHub:** https://github.com/KD-2004  

---

## Combined IdentityForge Description
**IdentityForge** is an open-source (`₹0` budget) enterprise IAM portfolio simulating **Nexora Technologies** (`500+` synthetic identities across 5 departments) using **24 containerized enterprise tools**: Evolveum midPoint, Samba AD DC, GLPI, Keycloak, Open Policy Agent, Grafana OSS, Nextcloud, JumpServer CE, OpenBao, and Wazuh SIEM. Out of 75 specified capabilities, 73 are live-verified end-to-end across a 15-step Joiner-to-Leaver workflow, 1 (`Z14`) is partially implemented, and 1 (`P13` DB TCP video) is transparently documented as a free-edition limitation.

---

## Project Repositories & Demonstration Videos

| Project | Repository URL | Inline Playable GitHub Videos & Releases (`v1.0.0`) | Focus Area |
| --- | --- | --- | --- |
| **IdentityForge (Master)** | https://github.com/KD-2004/IdentityForge | **8 Inline Videos on README Front Page** (`6m 28s` Full + `61.0s` Highlight + all 3 pillars) · [Releases](https://github.com/KD-2004/IdentityForge/releases/tag/v1.0.0) | Full IGA + Federation + PAM + SIEM Integration |
| **Identity360** | https://github.com/KD-2004/Identity360 | **2 Inline README Players** (`4m 09s` Full Demo + `53.5s` Highlight) · [Releases](https://github.com/KD-2004/Identity360/releases/tag/v1.0.0) | IGA, JML, RBAC, SoD, Access Certification, ITSM |
| **ZeroTrust IAM** | https://github.com/KD-2004/ZeroTrust-IAM | **2 Inline README Players** (`4m 13s` Full Demo + `57.1s` Highlight) · [Releases](https://github.com/KD-2004/ZeroTrust-IAM/releases/tag/v1.0.0) | SSO, MFA, WebAuthn, SAML 2.0, OIDC, PKCE, OPA, SCIM |
| **PrivilegeGuard** | https://github.com/KD-2004/PrivilegeGuard | **2 Inline README Players** (`4m 14s` Full Demo + `54.0s` Highlight) · [Releases](https://github.com/KD-2004/PrivilegeGuard/releases/tag/v1.0.0) | PAM, JIT, Dynamic Secrets, SSH Recording, SIEM |

---

## Resume-Ready Project Descriptions & ATS Bullets

### 1. Identity360 — Enterprise Identity Governance & Lifecycle Automation
*Evolveum midPoint | Samba AD | GLPI | FastAPI | Python | PostgreSQL | React/TypeScript*
- Engineered automated Joiner-Mover-Leaver (JML) provisioning, Segregation of Duties (SoD) conflict blocking, and access certification workflows across Evolveum midPoint `4.9.9`, Samba AD LDAPS (`500+` synthetic employees), and GLPI `11.0.14` REST APIs.
- Built scheduled Samba AD drift reconciliation, retryable idempotent provisioning queues, and automated compliance reporting mapped to ISO 27001, NIST SP 800-53, and CIS Controls v8.

### 2. ZeroTrust IAM — Enterprise SSO, MFA & Identity Federation
*Keycloak 26.8.2 | Samba AD LDAP | SAML 2.0 | OIDC | OAuth 2.0 PKCE | WebAuthn | OPA | SCIM 2.0*
- Configured Keycloak `26.8.2` as an authoritative enterprise IdP federated to Samba AD, delivering zero-prompt cross-protocol SSO across Nextcloud (SAML 2.0), Grafana OSS (OIDC), and a custom PKCE portal enforced by WebAuthn/TOTP ACR Level-of-Authentication (`acr=2`).
- Implemented fail-closed Open Policy Agent (OPA) Rego ABAC enforcement, RS256/JWKS validation with PostgreSQL JTI revocation cutoffs, and Keycloak native SCIM 2.0 user lifecycle synchronization.

### 3. PrivilegeGuard — Privileged Access Management & Identity Security Monitoring
*JumpServer CE | OpenBao | Wazuh SIEM | GLPI | PostgreSQL | Python | Paramiko*
- Deployed dual-approved Just-in-Time (JIT) SSH access orchestration bridging GLPI `TicketValidation` approvals with JumpServer CE (`PrivateToken` API, KoKo SSH bastion, downloadable asciicast session replays, and automatic session kill on expiry/termination).
- Integrated OpenBao dynamic read-only PostgreSQL role issuance (`v-token-*`), live Linux SSH password rotation (`chpasswd` + vault KV v2 sync without exposing secrets), restart lease reconciliation, and Wazuh `4.10.5` Rule `100101` incident escalation into GLPI.

---

## LinkedIn Project Announcement Draft
> Excited to share **IdentityForge** — an open-source, self-hosted enterprise IAM laboratory I built to simulate real-world identity governance, federation, and privileged access operations for a 500-employee organization (`Nexora Technologies`) using 24 live containers:
>
> - **Identity360 (`IGA`):** Evolveum midPoint + Samba AD + GLPI for Joiner-Mover-Leaver automation, SoD blocking, directory reconciliation & access certifications.
> - **ZeroTrust IAM (`Auth & Federation`):** Keycloak 26.8.2 + LDAP + WebAuthn/TOTP MFA (`acr=2`) + SAML 2.0 (Nextcloud) + OIDC (Grafana) + PKCE + SCIM 2.0 + fail-closed Open Policy Agent.
> - **PrivilegeGuard (`PAM & SIEM`):** JumpServer CE SSH bastion + OpenBao dynamic PostgreSQL credentials & live SSH rotation + Wazuh alerting into GLPI incidents.
>
> Verified end-to-end across a 15-step Joiner-to-Leaver lifecycle, isolated DB backup/restore parity, and 18 operational incident runbooks. Explore the master repository and individual pillars at https://github.com/KD-2004/IdentityForge!
> #IAM #CyberSecurity #ZeroTrust #PAM #IGA #Keycloak #OpenBao #midPoint #DevSecOps
