# IdentityForge — Dependency, Container Vulnerability & License Inventory

**Generated:** 2026-12-09  
**Software Licensing Budget:** ₹0 — Open-source and permanent free editions only  

---

## 1. Enterprise Infrastructure & IAM Products (`₹0` Licensing)

| Product | Pinned Image / Version | License | Cost |
| --- | --- | --- | --- |
| **Evolveum midPoint** | `evolveum/midpoint:4.9.9-alpine` | EUPL v1.1 / Apache 2.0 (Open Source) | ₹0 |
| **GLPI Community** | `glpi/glpi:11.0.14` | GPLv3 / AGPLv3 Free Core | ₹0 |
| **Samba AD DC** | Ubuntu `24.04` `samba-ad-dc` | GPLv3 | ₹0 |
| **Keycloak** | `quay.io/keycloak/keycloak:26.8.2` | Apache License 2.0 | ₹0 |
| **Open Policy Agent** | `openpolicyagent/opa:1.23.0-static` | Apache License 2.0 | ₹0 |
| **Grafana OSS** | `grafana/grafana-oss:11.4.0` | AGPLv3 | ₹0 |
| **Nextcloud** | `nextcloud:31.0.14-apache` | AGPLv3 | ₹0 |
| **JumpServer Community** | `jumpserver/jms_all:v4.10.22` | GPLv3 (Permanent Self-Hosted CE) | ₹0 |
| **OpenBao** | `quay.io/openbao/openbao:2.1.0` | MPL 2.0 | ₹0 |
| **Wazuh Stack** | `wazuh/wazuh-{manager,indexer,dashboard}:4.10.5` | GPLv2 / Apache 2.0 | ₹0 |
| **PostgreSQL / MariaDB / Redis** | `postgres:16-alpine`, `mariadb:10.11`, `redis:7-alpine` | PostgreSQL / GPLv2 / FOSS container | ₹0 |
| **NGINX / CoreDNS / Mailpit** | `nginx:1.27-alpine`, `coredns/coredns:1.12.0`, `axllent/mailpit:v1.21` | BSD-2 / Apache 2.0 / MIT | ₹0 |

---

## 2. Application Package Inventories & Audit Results

### 2.1 Python Dependencies (`requirements.lock.txt`, `84` Packages Scanned)
- Core runtime pinned in service `pyproject.toml` files & `requirements.lock.txt`: `fastapi==0.166.0`, `uvicorn==0.56.0`, `pydantic==2.14.4`, `pydantic-settings==2.16.4`, `sqlalchemy==2.1.10`, `psycopg[binary]==3.3.10`, `httpx==0.29.0`, `ldap3==2.9.1`, `pyjwt[crypto]==2.15.1`, `cryptography==51.0.1`, `defusedxml==0.7.1`, `pyotp==2.12.4`, `hvac==2.4.0`, `paramiko==5.1.0`.
- **Security Audit (`pip-audit --desc`):** `No known vulnerabilities found` (`0` vulnerabilities).
- **SBOM Output:** Full component list recorded in [`reports/sbom-and-security-scan.json`](./sbom-and-security-scan.json).

### 2.2 Frontend Node Dependencies (`identity360`, `zerotrust-iam`, `privilegeguard`, `master-dashboard`)
- Shared UI dependencies across all 4 React/TypeScript consoles: `react@^18.3.1`, `react-dom@^18.3.1`, `lucide-react@^0.460.0`, `tailwindcss@^4.0.0`, `@tailwindcss/vite@^4.0.0`, `@vitejs/plugin-react@^4.3.4`, `typescript@^5.6.3`, `vite@^6.0.1`.
- **Security Audit (`npm audit` across all 4 frontends):** `found 0 vulnerabilities` in all 4 projects.

---

## 3. Container Vulnerability Scan (`aquasec/trivy:0.58.2`, CRITICAL/HIGH)

Executed across **all 19 unique lab container images** (`images_succeeded: 19, images_failed: 0`), stored in [`reports/container-vuln-scan.json`](./container-vuln-scan.json):

| Container Image | Critical | High | Fixable (Crit+High) | Sample CVEs / Notes |
| --- | ---: | ---: | ---: | --- |
| `openpolicyagent/opa:1.23.0-static` | `0` | `0` | `0` | Clean static binary (`0` CVEs) |
| `identityforge-samba-ad` | `0` | `2` | `2` | Custom Ubuntu 24.04 Samba AD image |
| `identityforge-linux-web-01` | `0` | `2` | `2` | Custom Ubuntu 24.04 SSH asset image |
| `redis:7-alpine` | `0` | `7` | `7` | Alpine base |
| `quay.io/keycloak/keycloak:26.8.2` | `0` | `2` | `1` | Minimal UBI/Red Hat base |
| `postgres:16-alpine` | `1` | `25` | `26` | Alpine Go/OS tooling CVEs |
| `mariadb:10.11` | `1` | `27` | `28` | Upstream Debian libraries |
| `evolveum/midpoint:4.9.9-alpine` | `2` | `25` | `27` | Bundled Alpine/Java libs |
| `coredns/coredns:1.12.0` | `2` | `58` | `60` | Go stdlib OS network stack |
| `nginx:1.27-alpine` | `3` | `77` | `80` | Alpine/NGINX upstream OS libs |
| `axllent/mailpit:v1.21` | `3` | `81` | `84` | Go stdlib packages |
| `quay.io/openbao/openbao:2.1.0` | `4` | `86` | `86` | Go stdlib upstream CVEs |
| `glpi/glpi:11.0.14` | `5` | `321` | `172` | Debian/PHP ecosystem |
| `wazuh/wazuh-dashboard:4.10.5` | `6` | `106` | `112` | OpenSearch/Node runtime |
| `grafana/grafana-oss:11.4.0` | `9` | `144` | `152` | Alpine/Go upstream deps |
| `wazuh/wazuh-manager:4.10.5` | `9` | `164` | `173` | Ubuntu/Python runtime |
| `wazuh/wazuh-indexer:4.10.5` | `13` | `133` | `146` | OpenSearch Java runtime |
| `jumpserver/jms_all:v4.10.22` | `25` | `531` | `395` | Multi-runtime all-in-one CE image |
| `nextcloud:31.0.14-apache` | `53` | `1776` | `1636` | Full Debian Apache+PHP upstream stack |
| **Total Across 19 Unique Images** | **136** | **3567** | **3188** | **Isolated internal `.test` lab network; none exposed publicly** |
