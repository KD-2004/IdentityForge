# Identity360 — IGA & Lifecycle Architecture

```mermaid
flowchart LR
    HR["Synthetic HR Feed (20 / 500 Employees)"] -->|Joiner / Mover / Leaver| API["Identity360 FastAPI"]
    API -->|Evaluate Policies| SOD["SoD & Birthright Engine (POL-001..010)"]
    SOD -->|Allowed| APP["Multi-Stage Approval Engine"]
    SOD -->|Conflict e.g. SOD-001| BLK["Hard Block + Audit Event"]
    APP -->|Manager + Role Owner| PROV["Idempotent Provisioning Worker"]
    PROV -->|LDAP/LDAPS| AD["Samba AD DC (OUs & Groups)"]
    PROV -->|REST XML| MP["Evolveum midPoint 4.9"]
    PROV -->|REST v2 OAuth2| GLPI["GLPI Tickets & Incidents"]
    PROV -->|SMTP| MAIL["Mailpit Notifications"]
    PROV -->|SCIM 2.0 + Webhook| ZT["ZeroTrust IAM Session/SCIM Revoke"]
    PROV -->|HMAC Webhook| PAM["PrivilegeGuard JIT/Lease Revoke"]
    REC["Reconciliation Engine"] -->|Compare HR vs AD| AD
    REC -->|Orphan / Drift / Dormant| GLPI
```
