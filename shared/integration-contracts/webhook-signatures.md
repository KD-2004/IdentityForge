# Webhook & Inter-Service Event Signing Contract

All cross-service webhook calls (Identity360 -> ZeroTrust IAM, Identity360 -> PrivilegeGuard, Wazuh -> PrivilegeGuard) carry:

- `X-IdentityForge-Correlation-Id`: UUIDv4 correlation ID propagated across all audit logs
- `X-IdentityForge-Timestamp`: Unix epoch seconds (rejected if skew > 300s)
- `X-IdentityForge-Signature`: `sha256=<HMAC-SHA256(shared_secret, f"{timestamp}.{raw_body}")>`
- `X-IdentityForge-Idempotency-Key`: Deterministic key (`<event_type>:<employee_id>:<version>`) preventing duplicate side effects on retries
