# IdentityForge — Container Resource Consumption Report

**Host Platform:** Windows 11 · Docker Desktop (WSL2 Linux VM limit observed: `15.54 GiB`)  
**Measurement Method:** Direct `docker stats --no-stream` snapshot across all 24 simultaneous containers in the `full` profile (`deployment/deploy.ps1 -Profile full`).

---

## 1. Per-Container Measured Memory & Limits

| Compose Profile | Container | Image | Measured RAM Usage | Configured Limit | CPU % (Idle Snapshot) |
| --- | --- | --- | --- | --- | --- |
| `core` | `if-samba-ad` | `identityforge-samba-ad` | `216.1 MiB` | Host WSL2 cap | `22.64%` |
| `core` | `if-mariadb` | `mariadb:10.11` | `209.1 MiB` | Host WSL2 cap | `0.03%` |
| `core` | `if-postgres` | `postgres:16-alpine` | `157.7 MiB` | Host WSL2 cap | `16.87%` |
| `core` | `if-mailpit` | `axllent/mailpit:v1.21` | `28.24 MiB` | Host WSL2 cap | `0.00%` |
| `core` | `if-coredns` | `coredns/coredns:1.12.0` | `17.09 MiB` | Host WSL2 cap | `0.12%` |
| `core` | `if-nginx` | `nginx:1.27-alpine` | `10.15 MiB` | Host WSL2 cap | `0.00%` |
| `core` | `if-redis` | `redis:7-alpine` | `8.49 MiB` | Host WSL2 cap | `1.59%` |
| `identity360` | `if-midpoint` | `evolveum/midpoint:4.9.9-alpine` | `1.023 GiB` (~`1047.6 MiB`) | `2.5 GiB` | `4.35%` |
| `identity360` | `if-glpi` | `glpi/glpi:11.0.14` | `219.0 MiB` | `768 MiB` | `0.02%` |
| `zerotrust` | `if-keycloak` | `quay.io/keycloak/keycloak:26.8.2` | `680.8 MiB` | Host WSL2 cap | `0.35%` |
| `zerotrust` | `if-nextcloud` | `nextcloud:31.0.14-apache` | `244.7 MiB` | `768 MiB` | `0.02%` |
| `zerotrust` | `if-grafana` | `grafana/grafana-oss:11.4.0` | `73.23 MiB` | Host WSL2 cap | `0.49%` |
| `zerotrust` | `if-opa` | `openpolicyagent/opa:1.23.0-static` | `20.22 MiB` | `192 MiB` | `0.00%` |
| `privilegeguard` | `if-jumpserver` | `jumpserver/jms_all:v4.10.22` | `2.712 GiB` (~`2777.1 MiB`) | `4 GiB` | `17.66%` |
| `privilegeguard` | `if-openbao` | `quay.io/openbao/openbao:2.1.0` | `27.86 MiB` | Host WSL2 cap | `1.30%` |
| `assets` | `if-postgres-finance` | `postgres:16-alpine` | `42.86 MiB` | Host WSL2 cap | `10.28%` |
| `assets` | `if-postgres-hr` | `postgres:16-alpine` | `42.16 MiB` | Host WSL2 cap | `17.57%` |
| `assets` | `if-linux-app-01` | `identityforge-linux-app-01` | `2.92 MiB` | Host WSL2 cap | `0.00%` |
| `assets` | `if-linux-web-01` | `identityforge-linux-web-01` | `2.52 MiB` | Host WSL2 cap | `0.00%` |
| `assets` | `if-linux-db-01` | `identityforge-linux-db-01` | `2.15 MiB` | Host WSL2 cap | `0.00%` |
| `assets` | `if-linux-backup-01` | `identityforge-linux-backup-01` | `1.62 MiB` | Host WSL2 cap | `0.00%` |
| `monitoring` | `if-wazuh-indexer` | `wazuh/wazuh-indexer:4.10.5` | `908.8 MiB` | `1.5 GiB` | `1.27%` |
| `monitoring` | `if-wazuh-manager` | `wazuh/wazuh-manager:4.10.5` | `531.5 MiB` | `1 GiB` | `47.37%` |
| `monitoring` | `if-wazuh-dashboard` | `wazuh/wazuh-dashboard:4.10.5` | `194.0 MiB` | `1 GiB` | `0.18%` |

---

## 2. Profile Aggregation Summary

| Profile | Included Containers | Profile Delta RAM | Cumulative RAM (with `core`) |
| --- | --- | --- | --- |
| `core` | 7 containers | `646.9 MiB` (~`0.63 GiB`) | `~0.63 GiB` |
| `identity360` | +2 (`if-midpoint`, `if-glpi`) | `1,266.6 MiB` (~`1.24 GiB`) | `~1.87 GiB` |
| `zerotrust` | +4 (`if-keycloak`, `if-nextcloud`, `if-grafana`, `if-opa`) | `1,019.0 MiB` (~`1.00 GiB`) | `~1.63 GiB` |
| `privilegeguard` | +2 (`if-jumpserver`, `if-openbao`) | `2,805.0 MiB` (~`2.74 GiB`) | `~3.37 GiB` |
| `assets` | +6 (`if-postgres-*`, `if-linux-*`) | `94.2 MiB` (~`0.09 GiB`) | `~0.72 GiB` |
| `monitoring` | +3 (`if-wazuh-*`) | `1,634.3 MiB` (~`1.60 GiB`) | `~2.23 GiB` |
| **`full`** | **All 24 containers simultaneously** | **~`7.29 GiB` (up to ~`8.7 GiB` active peak)** | **~`7.29–8.70 GiB` / `15.54 GiB` WSL2 cap** |
