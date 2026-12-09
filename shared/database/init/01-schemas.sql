-- IdentityForge Shared PostgreSQL Initialization Script
-- Creates isolated databases/schemas for midPoint, Keycloak, and IdentityForge orchestration.
-- Authoritative IAM state stays in midPoint, Keycloak, OpenBao, JumpServer, and GLPI;
-- the identityforge database stores integration mappings, workflow state, and audit evidence.

CREATE DATABASE midpoint;
CREATE DATABASE keycloak;

\connect identityforge;

CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

CREATE TABLE IF NOT EXISTS departments (
    code VARCHAR(32) PRIMARY KEY,
    name VARCHAR(128) NOT NULL,
    manager_employee_id VARCHAR(32),
    cost_center VARCHAR(32) NOT NULL
);

CREATE TABLE IF NOT EXISTS employees (
    employee_id VARCHAR(32) PRIMARY KEY,
    username VARCHAR(128) UNIQUE NOT NULL,
    name VARCHAR(255) NOT NULL,
    first_name VARCHAR(128) NOT NULL,
    last_name VARCHAR(128) NOT NULL,
    email VARCHAR(255) UNIQUE NOT NULL,
    department VARCHAR(64) NOT NULL,
    designation VARCHAR(128) NOT NULL,
    manager VARCHAR(128),
    manager_id VARCHAR(32),
    employment_type VARCHAR(32) NOT NULL,
    joining_date DATE NOT NULL,
    termination_date DATE,
    assigned_roles JSONB NOT NULL DEFAULT '[]'::jsonb,
    account_status VARCHAR(32) NOT NULL DEFAULT 'active',
    location VARCHAR(128) NOT NULL,
    mfa_enrolled BOOLEAN NOT NULL DEFAULT FALSE,
    last_login_at TIMESTAMPTZ,
    contractor_expiry DATE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS identities (
    identity_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    employee_id VARCHAR(32) UNIQUE NOT NULL REFERENCES employees(employee_id) ON DELETE CASCADE,
    midpoint_oid VARCHAR(64),
    ad_dn VARCHAR(512),
    keycloak_id VARCHAR(64),
    glpi_user_id INTEGER,
    jumpserver_user_id VARCHAR(64),
    sync_status VARCHAR(32) NOT NULL DEFAULT 'pending',
    last_reconciled_at TIMESTAMPTZ,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS accounts (
    account_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    identity_id UUID NOT NULL REFERENCES identities(identity_id) ON DELETE CASCADE,
    target_system VARCHAR(64) NOT NULL,
    external_account_id VARCHAR(255) NOT NULL,
    account_username VARCHAR(128) NOT NULL,
    status VARCHAR(32) NOT NULL DEFAULT 'active',
    is_orphaned BOOLEAN NOT NULL DEFAULT FALSE,
    last_verified_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (target_system, external_account_id)
);

CREATE TABLE IF NOT EXISTS roles (
    role_id VARCHAR(64) PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    category VARCHAR(32) NOT NULL,
    department VARCHAR(64) NOT NULL,
    risk_level VARCHAR(32) NOT NULL,
    requires_approval BOOLEAN NOT NULL DEFAULT FALSE,
    ad_group VARCHAR(512),
    keycloak_role VARCHAR(128),
    midpoint_oid VARCHAR(64)
);

CREATE TABLE IF NOT EXISTS role_assignments (
    assignment_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    employee_id VARCHAR(32) NOT NULL REFERENCES employees(employee_id) ON DELETE CASCADE,
    role_id VARCHAR(64) NOT NULL REFERENCES roles(role_id),
    source VARCHAR(32) NOT NULL,
    status VARCHAR(32) NOT NULL DEFAULT 'active',
    granted_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    expires_at TIMESTAMPTZ,
    revoked_at TIMESTAMPTZ
);

CREATE TABLE IF NOT EXISTS access_requests (
    request_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    requester_employee_id VARCHAR(32) NOT NULL,
    target_employee_id VARCHAR(32) NOT NULL,
    role_id VARCHAR(64) NOT NULL,
    justification TEXT NOT NULL,
    duration_minutes INTEGER,
    status VARCHAR(32) NOT NULL DEFAULT 'pending',
    sod_checked BOOLEAN NOT NULL DEFAULT FALSE,
    sod_violation_detail TEXT,
    glpi_ticket_id INTEGER,
    sla_due_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS approvals (
    approval_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    request_id UUID NOT NULL REFERENCES access_requests(request_id) ON DELETE CASCADE,
    stage INTEGER NOT NULL,
    approver_role VARCHAR(64) NOT NULL,
    approver_employee_id VARCHAR(32),
    decision VARCHAR(32) NOT NULL DEFAULT 'pending',
    comment TEXT,
    decided_at TIMESTAMPTZ
);

CREATE TABLE IF NOT EXISTS lifecycle_events (
    event_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    employee_id VARCHAR(32) NOT NULL,
    event_type VARCHAR(32) NOT NULL,
    correlation_id VARCHAR(64) NOT NULL,
    before_state JSONB,
    after_state JSONB,
    status VARCHAR(32) NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS provisioning_jobs (
    job_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    employee_id VARCHAR(32) NOT NULL,
    target_system VARCHAR(64) NOT NULL,
    operation VARCHAR(64) NOT NULL,
    idempotency_key VARCHAR(128) UNIQUE NOT NULL,
    status VARCHAR(32) NOT NULL,
    attempts INTEGER NOT NULL DEFAULT 1,
    last_error TEXT,
    glpi_incident_id INTEGER,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS certification_campaigns (
    campaign_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name VARCHAR(255) NOT NULL,
    scope_department VARCHAR(64) NOT NULL,
    reviewer_employee_id VARCHAR(32) NOT NULL,
    status VARCHAR(32) NOT NULL DEFAULT 'open',
    due_at TIMESTAMPTZ NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS certification_items (
    item_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    campaign_id UUID NOT NULL REFERENCES certification_campaigns(campaign_id) ON DELETE CASCADE,
    employee_id VARCHAR(32) NOT NULL,
    role_id VARCHAR(64) NOT NULL,
    decision VARCHAR(32) NOT NULL DEFAULT 'pending',
    decided_at TIMESTAMPTZ,
    comment TEXT
);

CREATE TABLE IF NOT EXISTS assets (
    asset_id VARCHAR(64) PRIMARY KEY,
    hostname VARCHAR(128) NOT NULL,
    asset_type VARCHAR(32) NOT NULL,
    environment VARCHAR(32) NOT NULL,
    owner_employee_id VARCHAR(32) NOT NULL,
    sensitivity VARCHAR(32) NOT NULL,
    jumpserver_asset_id VARCHAR(64),
    status VARCHAR(32) NOT NULL DEFAULT 'active'
);

CREATE TABLE IF NOT EXISTS privileged_accounts (
    priv_account_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    asset_id VARCHAR(64) NOT NULL REFERENCES assets(asset_id),
    account_name VARCHAR(128) NOT NULL,
    account_type VARCHAR(32) NOT NULL,
    owner_employee_id VARCHAR(32),
    vault_path VARCHAR(255) NOT NULL,
    last_rotated_at TIMESTAMPTZ,
    rotation_status VARCHAR(32) NOT NULL DEFAULT 'healthy',
    last_used_at TIMESTAMPTZ
);

CREATE TABLE IF NOT EXISTS credential_leases (
    lease_id VARCHAR(128) PRIMARY KEY,
    request_id UUID,
    employee_id VARCHAR(32) NOT NULL,
    target_database VARCHAR(64) NOT NULL,
    role_name VARCHAR(64) NOT NULL,
    issued_username VARCHAR(128) NOT NULL,
    status VARCHAR(32) NOT NULL DEFAULT 'active',
    issued_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    expires_at TIMESTAMPTZ NOT NULL,
    revoked_at TIMESTAMPTZ
);

CREATE TABLE IF NOT EXISTS pam_sessions (
    session_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    employee_id VARCHAR(32) NOT NULL,
    asset_id VARCHAR(64) NOT NULL,
    protocol VARCHAR(32) NOT NULL,
    recording_supported BOOLEAN NOT NULL DEFAULT TRUE,
    recording_note TEXT,
    status VARCHAR(32) NOT NULL DEFAULT 'active',
    started_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    expires_at TIMESTAMPTZ NOT NULL,
    ended_at TIMESTAMPTZ
);

CREATE TABLE IF NOT EXISTS security_findings (
    finding_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    rule_id VARCHAR(32) NOT NULL,
    source_system VARCHAR(64) NOT NULL,
    severity VARCHAR(32) NOT NULL,
    employee_id VARCHAR(32),
    asset_id VARCHAR(64),
    title VARCHAR(255) NOT NULL,
    detail TEXT NOT NULL,
    status VARCHAR(32) NOT NULL DEFAULT 'open',
    glpi_incident_id INTEGER,
    detected_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    resolved_at TIMESTAMPTZ
);

CREATE TABLE IF NOT EXISTS incidents (
    incident_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    source_system VARCHAR(64) NOT NULL,
    glpi_ticket_id INTEGER,
    title VARCHAR(255) NOT NULL,
    severity VARCHAR(32) NOT NULL,
    status VARCHAR(32) NOT NULL DEFAULT 'open',
    reference_id VARCHAR(128),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS audit_events (
    event_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    service VARCHAR(64) NOT NULL,
    correlation_id VARCHAR(64) NOT NULL,
    actor VARCHAR(128) NOT NULL,
    action VARCHAR(128) NOT NULL,
    target VARCHAR(255) NOT NULL,
    outcome VARCHAR(32) NOT NULL,
    metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
    occurred_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS integration_health (
    system_name VARCHAR(64) PRIMARY KEY,
    project VARCHAR(32) NOT NULL,
    endpoint VARCHAR(255) NOT NULL,
    status VARCHAR(32) NOT NULL,
    latency_ms INTEGER,
    detail TEXT,
    checked_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_employees_dept_status ON employees(department, account_status);
CREATE INDEX IF NOT EXISTS idx_audit_events_occurred ON audit_events(occurred_at DESC);
CREATE INDEX IF NOT EXISTS idx_findings_status_sev ON security_findings(status, severity);
CREATE INDEX IF NOT EXISTS idx_leases_status_exp ON credential_leases(status, expires_at);
