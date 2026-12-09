# Compliance Framework Alignment — Nexora Technologies (IdentityForge)

> **Scope Notice:** This matrix maps implemented IdentityForge technical controls to industry security standards for educational and portfolio compliance demonstration. It does **not** constitute formal third-party certification.

| Control Domain | IdentityForge Implementation | ISO/IEC 27001:2022 | NIST SP 800-53 Rev 5 | CIS Controls v8 | Zero Trust Principles |
| --- | --- | --- | --- | --- | --- |
| Authoritative HR Onboarding & Birthright | `JMLEngine.onboard_employee`, `POL-001`, `role-birthright-employee.xml` | A.5.15, A.5.16 | AC-2, IA-4 | 5.1, 6.1 | Verify Explicitly |
| Mover Recalculation & Privilege Creep Prevention | `JMLEngine.move_employee`, `POL-006` | A.5.18 | AC-2(4), AC-6 | 6.2 | Least Privilege |
| Immediate Offboarding & Session Revocation | `JMLEngine.terminate_employee`, HMAC webhooks, SCIM `active=false`, `POL-002` | A.5.18, A.8.2 | AC-2(3), AC-12 | 5.3, 6.2 | Assume Breach |
| Segregation of Duties (SoD) | `sod_engine.py`, `policy-sod-payment.xml`, `POL-003` | A.5.3 | AC-5 | 6.8 | Least Privilege |
| Dual Approval & Periodic Certification | `approval_engine.py`, `certification_engine.py`, `POL-004`, `POL-008` | A.5.15, A.5.18 | AC-2(1), AC-2(7) | 6.8 | Verify Explicitly |
| Strong MFA, Passkeys & Short Token TTL | Keycloak TOTP/WebAuthn, `accessTokenLifespan=300s`, JTI denylist | A.5.17, A.8.5 | IA-2(1), IA-2(6) | 6.3, 6.4, 6.5 | Verify Explicitly |
| Attribute-Based Access Control (ABAC) | Open Policy Agent (`authz.rego`), OAuth2 JWT/JWKS validation | A.5.15, A.8.3 | AC-3, AC-4 | 6.8 | Verify Explicitly |
| Privileged JIT & Dynamic DB Secrets | JumpServer CE + OpenBao `database` plugin leases + TTL revocation | A.8.2, A.5.17 | AC-6(2), IA-5(1) | 5.4 | Least Privilege |
| Security Monitoring & Immutable Audit Trail | Wazuh Rules `100100-100120`, JSON correlation logs, GLPI incidents | A.5.24, A.8.15 | AU-2, AU-5, SI-4 | 8.2, 8.5, 17.1 | Assume Breach |
