# IdentityForge — API Reference & Integration Contracts

All custom FastAPI services expose interactive OpenAPI/Swagger documentation locally at `/docs` and OpenAPI JSON schemas at `/openapi.json`:
- **Master Gateway:** `http://127.0.0.1:8000/docs`
- **Identity360 IGA:** `http://127.0.0.1:8001/docs`
- **ZeroTrust IAM:** `http://127.0.0.1:8002/docs`
- **PrivilegeGuard PAM:** `http://127.0.0.1:8003/docs`

## Authentication & Authorization

- Protected endpoints require `Authorization: Bearer <RS256_JWT>` issued by **Keycloak `26.8.2`** (or `POST /api/auth/dev-token` in `development` mode only).
- Server-side RBAC enforces authorized roles (`iga-admin`, `hr-manager`, `it-sysadmin`, `nexora-admin`); unauthorized calls return `HTTP 401`/`403`.
- Cross-platform offboarding webhooks use **HMAC-SHA256** verification (`X-IdentityForge-Timestamp`, `X-IdentityForge-Signature`, `X-IdentityForge-Correlation-Id`); see [`shared/integration-contracts/webhook-signatures.md`](./shared/integration-contracts/webhook-signatures.md).

## Core Endpoints Summary

| Service | Method & Path | Purpose | Auth Required |
| --- | --- | --- | --- |
| Master (`:8000`) | `GET /api/master/overview` | Live cross-platform KPIs & health | Public dashboard read |
| Master (`:8000`) | `GET /api/identities/{employee_id}` | Employee 360° correlation | Public/token |
| Master (`:8000`) | `POST /api/reports/generate-all` | Export 9 compliance JSON reports | Admin/Operator |
| Identity360 (`:8001`) | `GET / POST /api/employees` | Authoritative HR employee inventory | JWT RBAC |
| Identity360 (`:8001`) | `POST /api/lifecycle/{joiner,mover,leaver}` | Execute JML workflows across AD/midPoint/Keycloak/GLPI | Admin RBAC |
| Identity360 (`:8001`) | `POST /api/access-requests` | Submit role request (enforces SoD `POL-003`) | Authenticated |
| Identity360 (`:8001`) | `POST /api/reconciliation/run` | Compare HR vs Samba AD & detect orphans | Admin RBAC |
| ZeroTrust (`:8002`) | `GET /api/protected/finance/ledger` | Protected resource gated by **fail-closed OPA** | Bearer JWT + MFA (`acr=2`) |
| ZeroTrust (`:8002`) | `POST /api/scim/v2/Users` | SCIM 2.0 provisioning & deactivation | SCIM/Service token |
| ZeroTrust (`:8002`) | `POST /api/sessions/revoke-user/{username}` | Keycloak SLO + JTI cutoff revocation | Admin RBAC |
| PrivilegeGuard (`:8003`) | `POST /api/privileged-requests` | Request JIT SSH access (creates GLPI Ticket + Validation) | Authenticated |
| PrivilegeGuard (`:8003`) | `POST /api/dynamic-credentials` | Issue OpenBao ephemeral PostgreSQL `v-token-*` role | Approved + RBAC |
| PrivilegeGuard (`:8003`) | `POST /api/credential-leases/{lease_id}/revoke` | Revoke OpenBao lease & `DROP ROLE` | Admin RBAC |
| PrivilegeGuard (`:8003`) | `POST /api/credentials/{id}/rotate` | Rotate OpenBao KV v2 + Linux `chpasswd` + JumpServer | Admin RBAC |
| PrivilegeGuard (`:8003`) | `GET /api/sessions/{session_id}/replay` | Retrieve JumpServer KoKo SSH asciicast archive | Admin RBAC |

## Integration Contracts

- Event schemas: [`shared/integration-contracts/events.schema.json`](./shared/integration-contracts/events.schema.json)
- SCIM contract: [`shared/integration-contracts/scim-contract.json`](./shared/integration-contracts/scim-contract.json)
- HMAC signature specification: [`shared/integration-contracts/webhook-signatures.md`](./shared/integration-contracts/webhook-signatures.md)
