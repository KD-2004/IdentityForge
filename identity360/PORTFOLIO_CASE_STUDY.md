# Identity360 — Portfolio Case Study

## Problem Statement & Requirements
Organizations onboarding and transferring staff manually suffer from orphaned accounts, privilege creep, and toxic Separation of Duties combinations. Identity360 addresses `I01–I25` by pairing **Evolveum midPoint `4.9.9`**, **Samba AD DC**, **GLPI `11.0.14`**, and **Mailpit** with a FastAPI orchestration layer and React governance console for 500+ synthetic employees.

## Architecture & Engineering Decisions
- **Native IGA vs Custom Scripts:** Delegated authoritative `UserType` records, `ObjectTemplate` mappings, SoD role exclusions (`policy-sod-payment.xml`), and quarterly access certification campaigns to Evolveum midPoint rather than faking governance logic in Python.
- **WSL2 Samba AD Constraints:** Stored AD databases on Linux ext4 Docker volumes (`samba_data`, `samba_etc`) to preserve NT ACL/xattr semantics on Windows hosts and standardized connector calls on LDAPS (`:1636`).
- **Idempotency & Resilience:** Backed provisioning jobs with `idempotency_key` constraints, retry counters (`attempts`), and a `120s` background cycle that expires temporary contractor grants and sweeps AD drift automatically.

## Verification & Results
- `10/10` acceptance scenarios (`test_acceptance_iga.py`) passing in isolated SQLite + stubs.
- `0` `ruff` and `0` `mypy` issues across 25 Python source files; Vite/TS build clean.
- Live 15-step verification confirmed midPoint OID creation, Samba AD `UAC=512` <-> `514` transitions, GLPI tickets, Mailpit emails, and cross-system leaver webhooks.
