# RB-10: Employee Loses MFA Device (Identity Recovery)

## Problem Description
An employee loses their FreeOTP device or WebAuthn passkey and cannot satisfy MFA challenges during SSO login.

## Business Impact
Employee locked out of corporate apps; risk of social-engineering MFA reset if unverified.

## Diagnostic Process
1. Verify employee active employment status in Identity360 (`GET /api/identities/{employee_id}`).
2. Confirm MFA enrollment status in ZeroTrust IAM (`GET /api/reports/mfa-enrollment`) and Keycloak user credentials tab.
3. Validate employee identity out-of-band via manager verification + GLPI recovery ticket.

## Root Cause
Lost/replaced mobile hardware without backup TOTP seed or secondary WebAuthn passkey.

## Resolution
1. In Keycloak Admin Console (or ZeroTrust `POST /api/auth/mfa/enroll` after identity verification), clear the lost TOTP credential and issue a temporary enrollment action.
2. Revoke any existing sessions (`POST /api/sessions/revoke-user/{username}`) to eliminate risk from the lost device.
3. Require user to enroll a fresh FreeOTP TOTP token and backup passkey.

## Verification
- Confirm old TOTP code fails and newly enrolled TOTP authenticates with `mfa_verified: true`.

## Preventive Controls
- Dual recovery verification (HR status active + Manager GLPI approval) and encouraging secondary WebAuthn passkeys.

## Incident Closure
Log recovery correlation ID and GLPI approval ticket reference in audit trail.
