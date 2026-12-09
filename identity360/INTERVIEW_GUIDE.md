# Identity360 — IGA Technical Interview Guide

## Core Concepts & Interview Q&A

### 1. What is JML (Joiner-Mover-Leaver) and how did you prevent privilege creep?
- **Joiner:** HR record triggers birthright role (`POL-001`), department role assignment, Samba AD OU placement, midPoint `UserType`, GLPI ticket, and Mailpit welcome email.
- **Mover:** Changing an employee from Finance to IT recalculates required entitlements and **automatically strips prior Finance AD groups** while preserving core birthright access (`POL-006`).
- **Leaver:** Terminated status moves the account to `OU=Disabled`, sets `userAccountControl=514`, disables midPoint activation, pushes SCIM `active=false` to Keycloak, and sends signed HMAC webhooks to ZeroTrust IAM and PrivilegeGuard.

### 2. How do you enforce Segregation of Duties (SoD)?
- `sod_engine.py` (`POL-003`) and midPoint `policy-sod-payment.xml` block conflicting roles (such as payment creation + payment approval) **before** approval routing or provisioning occurs, recording an immutable audit event.

### 3. How does Reconciliation detect unauthorized AD changes?
- `ReconciliationEngine` compares expected database/HR entitlements against live Samba AD LDAP memberships (`120s` scheduler or manual sweep). Unowned AD accounts are flagged as orphaned (`POL-009`) and unexpected group additions are surfaced for remediation.
