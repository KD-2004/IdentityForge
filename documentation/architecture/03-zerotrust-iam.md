# ZeroTrust IAM — Federation, MFA & ABAC Architecture

```mermaid
flowchart LR
    USER["Employee Browser / FreeOTP TOTP / WebAuthn Passkey"] -->|OIDC + PKCE S256 + browser-loa ACR 2| PORTAL["Employee Access Portal (:3002)"]
    PORTAL --> KC["Keycloak 26.8.2 (Authoritative IdP & SCIM 2.0)"]
    KC -->|LDAP Federation| AD["Samba AD DC (corp.nexora.test)"]
    KC -->|SAML 2.0 POST Binding| NC["Nextcloud Files (:8084)"]
    KC -->|OIDC + Role Mapping| GRAF["Grafana OSS (:3030)"]
    PORTAL -->|Bearer RS256 JWT| BIZ["ZeroTrust Protected Business API (:8002)"]
    BIZ -->|Verify JWKS + Exp + Aud + Revoked JTI| JWT["Token Verifier"]
    JWT -->|Evaluate Subject + acr + Resource| OPA["Open Policy Agent 1.23.0 (Fail-Closed)"]
    OPA -->|Allow / Fail-Closed Deny| BIZ
    IGA["Identity360"] -->|SCIM 2.0 + HMAC Offboard Webhook| ZT["ZeroTrust SCIM & Session Revoker"]
    ZT -->|Disable User & Revoke Sessions + Native SCIM| KC
```
