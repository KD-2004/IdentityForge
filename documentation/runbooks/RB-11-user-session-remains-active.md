# RB-11: User Session Remains Active After Logout or Revocation

## Problem Description
After Single Logout or administrative revocation, a user or downstream application continues accepting a previously issued session or bearer token.

## Business Impact
Session persistence beyond intended termination boundary.

## Diagnostic Process
1. Query `GET /api/admin/overview` in ZeroTrust IAM (`:8002`) for `active_sessions`.
2. Inspect access token `exp` and `jti` claims; verify whether downstream API validates token revocation / short TTL.
3. Check Keycloak Realm `nexora` -> Sessions for active client sessions.

## Root Cause
Stateless JWTs remain valid until `exp` unless checked against a JTI denylist/introspection endpoint or configured with short lifespans (`accessTokenLifespan = 300s`).

## Resolution
1. Execute `POST /api/sessions/revoke-user/{username}` (adds active JTIs to revocation denylist and invokes Keycloak `/logout`).
2. Confirm downstream business API calls check `ZtSessionModel.status == 'revoked'` via `validate_jwt_token`.

## Verification
- Replay previously captured access token against `GET /api/portal/me` and `GET /api/protected/finance/ledger` -> must return `HTTP 401`.

## Preventive Controls
- 5-minute access token lifespan (`accessTokenLifespan: 300`), `revokeRefreshToken: true`, and JTI denylist check on protected APIs (documented in `zerotrust-iam/docs/token-revocation-behavior.md`).

## Incident Closure
Record revocation confirmation and token replay `401` verification in GLPI.
