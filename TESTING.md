# IdentityForge — Testing & Verification Guide

All verification falls into two explicit categories: **isolated unit/acceptance tests** (using SQLite + deterministic stubs) and **live enterprise integration tests** (against the 24 running Docker containers).

## 1. Isolated Unit, Policy & Static Analysis Checks

```powershell
# Static lint (ruff) and type checking (mypy)
.\.venv\Scripts\ruff.exe check identity360 zerotrust-iam privilegeguard master-dashboard integration-tests
(cd identity360; ..\.venv\Scripts\mypy.exe -p app --config-file pyproject.toml)
(cd zerotrust-iam; ..\.venv\Scripts\mypy.exe -p app --config-file pyproject.toml)
(cd privilegeguard; ..\.venv\Scripts\mypy.exe -p app --config-file pyproject.toml)
(cd master-dashboard; ..\.venv\Scripts\mypy.exe -p app --config-file pyproject.toml)

# Acceptance test suites (isolated SQLite + mocked external connectors)
(cd identity360; ..\.venv\Scripts\pytest.exe -v)      # 10 passed
(cd zerotrust-iam; ..\.venv\Scripts\pytest.exe -v)    # 4 passed
(cd privilegeguard; ..\.venv\Scripts\pytest.exe -v)   # 3 passed

# OPA Rego unit tests (live OPA container)
docker exec if-opa /opa test /policies -v              # PASS: 4/4

# Frontend TypeScript & Vite production builds
npm --prefix identity360/frontend run build
npm --prefix zerotrust-iam/frontend run build
npm --prefix privilegeguard/frontend run build
npm --prefix master-dashboard/frontend run build
```

## 2. Live Cross-Platform Integration & E2E Tests

Requires `deploy.ps1 -Profile full` and `start-apps.ps1` running:

```powershell
# Interactive Playwright UI functional tests + metric consistency (:3000-:3003)
.\.venv\Scripts\python.exe -u .\integration-tests\e2e\test_dashboards.py

# Full 15-step Joiner -> SSO -> PAM -> OpenBao -> Leaver -> Reports E2E suite
.\.venv\Scripts\python.exe -u .\integration-tests\test_live_e2e_journey.py
```

## 3. Security, SBOM & Container Scans

```powershell
.\.venv\Scripts\pip-audit.exe --desc
npm --prefix identity360/frontend audit
.\.venv\Scripts\python.exe .\deployment\sbom_and_audit.py
```
See [`reports/IDENTITYFORGE_IMPLEMENTATION_REPORT.md`](./reports/IDENTITYFORGE_IMPLEMENTATION_REPORT.md) for latest observed outputs across all suites and Trivy (`19/19` images).
