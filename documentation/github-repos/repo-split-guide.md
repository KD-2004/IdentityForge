# GitHub Multi-Repository Split & Hygiene Guide (Section 12)

IdentityForge is organized so it cleanly splits into four public GitHub repositories (`KD-2004/IdentityForge`, `KD-2004/Identity360`, `KD-2004/ZeroTrust-IAM`, `KD-2004/PrivilegeGuard`) after secret sanitization:

| Repository | Source Subtree | Primary Topics |
| --- | --- | --- |
| `KD-2004/IdentityForge` | Root (`infrastructure/`, `shared/`, `master-dashboard/`, `integration-tests/`, `deployment/`, `documentation/`, `reports/`) | `iam`, `enterprise-lab`, `devsecops`, `iga`, `pam` |
| `KD-2004/Identity360` | `F:\IdentityForge\identity360\` | `iga`, `jml`, `midpoint`, `ldap`, `glpi` |
| `KD-2004/ZeroTrust-IAM` | `F:\IdentityForge\zerotrust-iam\` | `keycloak`, `saml`, `oidc`, `oauth2`, `scim`, `opa` |
| `KD-2004/PrivilegeGuard` | `F:\IdentityForge\privilegeguard\` | `pam`, `openbao`, `jumpserver`, `wazuh`, `jit` |

## Pre-Push Hygiene Checklist
1. Confirm `.env`, `infrastructure/certificates/out/*.key`, `*.sqlite`, `deployment/backups/`, and `session-recordings/` are untracked via `git status --ignored`.
2. Run `python deployment/sbom_and_audit.py` to scan for accidental secrets and generate SBOM manifests.
3. Never commit synthetic passwords from `.env` outside `.env.example` placeholders.
