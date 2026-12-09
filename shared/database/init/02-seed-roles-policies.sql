\connect identityforge;

INSERT INTO departments (code, name, manager_employee_id, cost_center) VALUES
    ('IT', 'Information Technology', 'EMP-0001', 'CC-100'),
    ('Finance', 'Finance & Accounting', 'EMP-0002', 'CC-200'),
    ('HR', 'Human Resources', 'EMP-0003', 'CC-300'),
    ('Sales', 'Enterprise Sales', 'EMP-0004', 'CC-400'),
    ('Operations', 'Global Operations', 'EMP-0005', 'CC-500')
ON CONFLICT (code) DO NOTHING;

INSERT INTO roles (role_id, name, category, department, risk_level, requires_approval, ad_group, keycloak_role, midpoint_oid) VALUES
    ('ROLE_EMPLOYEE_STANDARD', 'Standard Employee Access', 'birthright', 'ALL', 'low', false, 'CN=Nexora-All-Employees,OU=Groups,DC=corp,DC=nexora,DC=test', 'nexora-employee', '10000000-0000-0000-0000-000000000101'),
    ('ROLE_CONTRACTOR_LIMITED', 'Time-Limited Contractor Access', 'birthright', 'ALL', 'medium', true, 'CN=Nexora-Contractors,OU=Groups,DC=corp,DC=nexora,DC=test', 'nexora-contractor', '10000000-0000-0000-0000-000000000102'),
    ('ROLE_IT_DEVELOPER', 'IT Application Developer', 'department', 'IT', 'medium', false, 'CN=IT-Developers,OU=Groups,DC=corp,DC=nexora,DC=test', 'it-developer', '10000000-0000-0000-0000-000000000201'),
    ('ROLE_IT_SYSADMIN', 'IT System Administrator', 'privileged', 'IT', 'critical', true, 'CN=IT-SysAdmins,OU=Groups,DC=corp,DC=nexora,DC=test', 'it-sysadmin', '10000000-0000-0000-0000-000000000202'),
    ('ROLE_FINANCE_ACCOUNTANT', 'Finance Accountant', 'department', 'Finance', 'medium', false, 'CN=Finance-Accountants,OU=Groups,DC=corp,DC=nexora,DC=test', 'finance-accountant', '10000000-0000-0000-0000-000000000301'),
    ('ROLE_FINANCE_PAYMENT_CREATOR', 'Finance Payment Creator', 'sensitive', 'Finance', 'high', true, 'CN=Finance-Payment-Creators,OU=Groups,DC=corp,DC=nexora,DC=test', 'finance-payment-creator', '10000000-0000-0000-0000-000000000302'),
    ('ROLE_FINANCE_PAYMENT_APPROVER', 'Finance Payment Approver', 'sensitive', 'Finance', 'critical', true, 'CN=Finance-Payment-Approvers,OU=Groups,DC=corp,DC=nexora,DC=test', 'finance-payment-approver', '10000000-0000-0000-0000-000000000303'),
    ('ROLE_FINANCE_DB_ANALYST_JIT', 'Temporary Finance DB Read Analyst', 'temporary', 'Finance', 'high', true, 'CN=Finance-DB-JIT,OU=Groups,DC=corp,DC=nexora,DC=test', 'finance-db-jit', '10000000-0000-0000-0000-000000000304'),
    ('ROLE_HR_EXECUTIVE', 'HR Executive', 'department', 'HR', 'medium', false, 'CN=HR-Executives,OU=Groups,DC=corp,DC=nexora,DC=test', 'hr-executive', '10000000-0000-0000-0000-000000000401'),
    ('ROLE_HR_MANAGER', 'HR Manager', 'sensitive', 'HR', 'high', true, 'CN=HR-Managers,OU=Groups,DC=corp,DC=nexora,DC=test', 'hr-manager', '10000000-0000-0000-0000-000000000402'),
    ('ROLE_SALES_EXECUTIVE', 'Sales Executive', 'department', 'Sales', 'low', false, 'CN=Sales-Executives,OU=Groups,DC=corp,DC=nexora,DC=test', 'sales-executive', '10000000-0000-0000-0000-000000000501'),
    ('ROLE_SALES_MANAGER', 'Sales Manager', 'department', 'Sales', 'medium', true, 'CN=Sales-Managers,OU=Groups,DC=corp,DC=nexora,DC=test', 'sales-manager', '10000000-0000-0000-0000-000000000502'),
    ('ROLE_OPS_OPERATOR', 'Operations Specialist', 'department', 'Operations', 'low', false, 'CN=Ops-Operators,OU=Groups,DC=corp,DC=nexora,DC=test', 'ops-operator', '10000000-0000-0000-0000-000000000601'),
    ('ROLE_OPS_MANAGER', 'Operations Manager', 'sensitive', 'Operations', 'high', true, 'CN=Ops-Managers,OU=Groups,DC=corp,DC=nexora,DC=test', 'ops-manager', '10000000-0000-0000-0000-000000000602'),
    ('ROLE_PAM_ADMIN_JIT', 'Temporary Privileged Infrastructure Admin', 'privileged', 'IT', 'critical', true, 'CN=PAM-JIT-Eligible,OU=Groups,DC=corp,DC=nexora,DC=test', 'pam-jit-eligible', '10000000-0000-0000-0000-000000000701')
ON CONFLICT (role_id) DO NOTHING;

INSERT INTO assets (asset_id, hostname, asset_type, environment, owner_employee_id, sensitivity, status) VALUES
    ('linux-web-01', 'linux-web-01.corp.nexora.test', 'linux_vm', 'production', 'EMP-0001', 'medium', 'active'),
    ('linux-app-01', 'linux-app-01.corp.nexora.test', 'linux_vm', 'production', 'EMP-0001', 'high', 'active'),
    ('linux-db-01', 'linux-db-01.corp.nexora.test', 'linux_vm', 'production', 'EMP-0001', 'critical', 'active'),
    ('linux-backup-01', 'linux-backup-01.corp.nexora.test', 'linux_vm', 'production', 'EMP-0005', 'critical', 'active'),
    ('postgres-finance', 'postgres-finance.corp.nexora.test', 'database', 'production', 'EMP-0002', 'critical', 'active'),
    ('postgres-hr', 'postgres-hr.corp.nexora.test', 'database', 'production', 'EMP-0003', 'critical', 'active'),
    ('automation-service', 'automation-service.corp.nexora.test', 'service_identity', 'production', 'EMP-0001', 'high', 'active')
ON CONFLICT (asset_id) DO NOTHING;
