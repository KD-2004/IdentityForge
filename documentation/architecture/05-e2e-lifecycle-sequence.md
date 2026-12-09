# End-to-End Enterprise IAM Lifecycle Sequence (Section 16 Demonstration)

```mermaid
sequenceDiagram
    autonumber
    participant HR as HR System
    participant IGA as Identity360
    participant AD as Samba AD DC
    participant ZT as ZeroTrust IAM / Keycloak
    participant PAM as PrivilegeGuard
    participant BAO as OpenBao
    participant MGR as Manager & Owner

    HR->>IGA: Onboard Employee (e.g., Rahul / Mehak, Finance Accountant)
    IGA->>MP: Native midPoint REST XML User + Role/SoD Provisioning (:8080)
    IGA->>AD: Provision OU=Finance,OU=Employees + Finance-Accountants (UAC=512)
    IGA->>ZT: Keycloak 26.8.2 SCIM 2.0 Create User (active=true)
    Note over IGA: GLPI 11 Onboarding Ticket & Mailpit SMTP Welcome Email sent

    HR->>ZT: Enroll WebAuthn Passkey / FreeOTP TOTP + Login (browser-loa ACR=2)
    ZT-->>HR: Short-lived RS256 Access Token (300s TTL, amr/acr verified)
    HR->>ZT: Access Finance Ledger (OPA Fail-Closed ALLOW) + Grafana (OIDC) + Nextcloud (SAML)

    HR->>PAM: Request 30m Dynamic Finance DB Credential + JIT Linux Server Access
    PAM->>MGR: Route Dual Approval via GLPI HLAPI Validation & Owner Approval
    MGR-->>PAM: Approved -> Sync JumpServer CE Asset Permission (KoKo :2222)
    PAM->>BAO: GET /v1/database/creds/finance-readonly
    BAO-->>PAM: Ephemeral PostgreSQL v-token-* Role + Lease ID (TTL 30m)
    Note over PAM: KoKo SSH asciicast replay downloaded; secret values redacted

    HR->>IGA: Terminate Employee (Leaver event)
    IGA->>AD: Disable account (UAC=514), move to OU=Disabled, strip groups
    IGA->>MP: Set activation administrativeStatus=disabled
    IGA->>ZT: HMAC Offboard Webhook -> Keycloak disable + SLO + SCIM active=false
    IGA->>PAM: HMAC Offboard Webhook -> Kill KoKo SSH + Revoke JIT & OpenBao Leases
    Note over IGA,PAM: Wazuh Rule 100101 + GLPI Incident + 9 Master Compliance Reports emitted
```
