# IdentityForge Architecture

See the full system, project, and end-to-end lifecycle Mermaid diagrams in:
- [01-master-architecture.md](./documentation/architecture/01-master-architecture.md)
- [02-identity360-iga.md](./documentation/architecture/02-identity360-iga.md)
- [03-zerotrust-iam.md](./documentation/architecture/03-zerotrust-iam.md)
- [04-privilegeguard-pam.md](./documentation/architecture/04-privilegeguard-pam.md)
- [05-e2e-lifecycle-sequence.md](./documentation/architecture/05-e2e-lifecycle-sequence.md)

## Private Domain Topology (`.nexora.test`)
All web services terminate TLS at NGINX (`172.28.0.20`) with a local Nexora Root CA and resolve internally via CoreDNS (`172.28.0.10`):
- `identityforge.nexora.test` — Master Console
- `iga.nexora.test` — Identity360 + midPoint
- `sso.nexora.test` — Keycloak 26.8.2
- `portal.nexora.test` — ZeroTrust Employee Portal
- `helpdesk.nexora.test` — GLPI 11
- `files.nexora.test` — Nextcloud (SAML 2.0)
- `analytics.nexora.test` — Grafana OSS (OIDC)
- `pam.nexora.test` — PrivilegeGuard + JumpServer CE
- `vault.nexora.test` — OpenBao 2.1.0
- `security.nexora.test` — Wazuh Dashboard
- `dc01.corp.nexora.test` — Samba AD Domain Controller
