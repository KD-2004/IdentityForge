# VirtualBox VM Topology for Full Multi-Node Lab Deployment

> Note: These VirtualBox specifications mirror Section 4.2 of the master architecture for a 32 GB RAM host (i7-9750H).
> Because running all 5 VMs concurrently consumes ~28 GB before Windows 11 overhead, use profile-based startup (`DC01` + current project VM), or run the Docker Compose profile stack directly via Docker Desktop WSL2.

| VM | Hostname | vCPU | RAM | Disk | Services |
| --- | --- | ---: | ---: | ---: | --- |
| `DC01` | `dc01.corp.nexora.test` | 2 | 2 GB | 20 GB | Samba AD DC, DNS, Kerberos |
| `IAM01` | `iga.nexora.test` | 4 | 10 GB | 80 GB | midPoint, Keycloak, PostgreSQL, GLPI, Mailpit |
| `PAM01` | `pam.nexora.test` | 4 | 6 GB | 60 GB | JumpServer CE, OpenBao |
| `MON01` | `security.nexora.test` | 4 | 8 GB | 80 GB | Wazuh Manager/Indexer/Dashboard, Grafana |
| `ASSET01` | `assets.corp.nexora.test` | 2 | 2 GB | 30 GB | Managed Linux servers, Postgres Finance/HR DBs |
