# IdentityForge — Master Enterprise IAM Architecture

```mermaid
flowchart TB
    subgraph Users["Nexora Technologies (500 Synthetic Employees)"]
        EMP["Employees & Managers"]
        ENG["IT / SRE Engineers"]
        AUD["Auditors & Security Ops"]
    end

    subgraph Gateway["Edge & PKI (nexora.test)"]
        DNS["CoreDNS (172.28.0.10)"]
        NGX["NGINX TLS Proxy (Nexora Root CA)"]
    end

    subgraph P1["Project 1 — Identity360 (IGA)"]
        HR["Synthetic HR System"]
        MP["Evolveum midPoint 4.9"]
        IGA_API["Identity360 FastAPI (:8001)"]
        IGA_UI["Identity360 Console (:3001)"]
        GLPI["GLPI 11 ITSM (:8082)"]
        MAIL["Mailpit SMTP (:1025/:8025)"]
    end

    subgraph Directory["Core Identity & Data Plane"]
        AD["Samba AD DC (corp.nexora.test)"]
        PG["PostgreSQL 16 (identityforge / midpoint / keycloak)"]
    end

    subgraph P2["Project 2 — ZeroTrust IAM"]
        KC["Keycloak 26.8.2 (OIDC/SAML/SCIM)"]
        OPA["Open Policy Agent (:8181)"]
        ZT_API["ZeroTrust API (:8002)"]
        ZT_UI["Employee Portal (:3002)"]
        NC["Nextcloud (SAML 2.0)"]
        GRAF["Grafana OSS (OIDC)"]
    end

    subgraph P3["Project 3 — PrivilegeGuard (PAM)"]
        JMS["JumpServer CE (:8083/:2222)"]
        BAO["OpenBao 2.1.0 (:8200)"]
        WAZ["Wazuh Manager (:55000)"]
        PAM_API["PrivilegeGuard API (:8003)"]
        PAM_UI["PrivilegeGuard Console (:3003)"]
        ASSETS["4 Linux SSH Assets + Finance/HR PostgreSQL"]
    end

    subgraph Master["Unified Enterprise Console"]
        M_API["Master Aggregator API (:8000)"]
        M_UI["Master Dashboard (:3000)"]
    end

    EMP --> NGX
    ENG --> NGX
    AUD --> NGX
    NGX --> M_UI
    NGX --> IGA_UI
    NGX --> ZT_UI
    NGX --> PAM_UI

    HR --> IGA_API
    IGA_API --> MP
    IGA_API --> AD
    IGA_API --> GLPI
    IGA_API --> MAIL
    IGA_API -->|SCIM 2.0 + HMAC Offboard| ZT_API
    IGA_API -->|HMAC Offboard| PAM_API

    KC -->|LDAP Federation| AD
    ZT_API --> KC
    ZT_API --> OPA
    KC -->|SAML 2.0| NC
    KC -->|OIDC| GRAF

    PAM_API --> BAO
    PAM_API --> JMS
    PAM_API --> WAZ
    PAM_API --> GLPI
    BAO -->|Dynamic DB Roles| ASSETS
    JMS -->|Brokered SSH| ASSETS

    M_API --> IGA_API
    M_API --> ZT_API
    M_API --> PAM_API
```
