# Token Lifetimes, Single Logout (SLO) & Session Revocation Behavior

1. **Keycloak Access Token Lifespan:** Configured to `300 seconds` (`5 minutes`) in `nexora-realm.json` (`accessTokenLifespan: 300`), with single-use refresh token rotation (`revokeRefreshToken: true`, `refreshTokenMaxReuse: 0`).
2. **Why Stateless JWTs Persist Until Expiry:** Self-contained RS256 access tokens validated solely via JWKS public keys remain cryptographically valid until `exp` even after a user clicks Logout.
3. **Mitigation Implemented in ZeroTrust IAM:**
   - Protected Business APIs (`routes_apps.py`) query `ZtSessionModel` by `jti` on every request so `POST /api/auth/logout`, `POST /api/sessions/revoke-user/{username}`, SCIM `active=false`, and Identity360 `offboard` webhooks reject revoked tokens immediately (`HTTP 401`).
   - External apps (Nextcloud SAML 2.0, Grafana OIDC) terminate sessions via Keycloak frontchannel/backchannel logout endpoints and short token lifetimes.
