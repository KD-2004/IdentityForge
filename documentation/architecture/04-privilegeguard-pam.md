# PrivilegeGuard — PAM, Dynamic Secrets & Security Monitoring

```mermaid
flowchart LR
    ENG["Engineer / Analyst"] -->|1. JIT or DB Request| API["PrivilegeGuard API (:8003) + 60s Scheduler"]
    API -->|2. HLAPI Ticket + Validation| GLPI["GLPI 11 Helpdesk (:8082)"]
    MGR["Manager & Asset Owner"] -->|3. Dual Approval / GLPI Sync| API
    API -->|4a. Asset-Perm + Secret Sync| JMS["JumpServer CE v4.10.22 (:8083 / KoKo :2222)"]
    API -->|4b. Dynamic Lease / KV v2 Rotation| BAO["OpenBao 2.1.0 (:8200)"]
    BAO -->|5. Ephemeral v-token-* Role| PGDB["postgres-finance / postgres-hr (:5433/:5434)"]
    ENG -->|6. Recorded KoKo SSH Session| JMS --> LINUX["linux-web/app/db/backup-01 (:2201-:2204)"]
    API -->|7. Expiration / Restart Reconcile + chpasswd| BAO
    BAO -->|8. pg_terminate_backend + DROP ROLE| PGDB
    WAZ["Wazuh 4.10.5 Manager + Indexer (JSON Rules 100100-100120)"] -->|9. custom-glpi + Indexer Poll| API
    API -->|10. Security Findings & GLPI Incidents| GLPI
```
