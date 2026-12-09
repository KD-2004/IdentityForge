package nexora.authz_test

import rego.v1
import data.nexora.authz

test_allow_active_finance_mfa_user if {
    authz.allow with input as {
        "subject": {
            "username": "rahul.sharma",
            "account_status": "active",
            "department": "Finance",
            "employment_type": "Full-Time",
            "mfa_verified": true,
            "roles": ["nexora-employee", "finance-accountant"],
        },
        "resource": {
            "name": "finance-ledger",
            "department": "Finance",
            "sensitivity": "high",
            "requires_mfa": true,
            "required_roles": ["finance-accountant"],
        },
    }
}

test_deny_terminated_employee if {
    not authz.allow with input as {
        "subject": {
            "username": "sanjay.verma",
            "account_status": "terminated",
            "department": "Sales",
            "employment_type": "Full-Time",
            "mfa_verified": true,
            "roles": ["sales-executive"],
        },
        "resource": {
            "name": "portal",
            "department": "ALL",
            "sensitivity": "low",
            "requires_mfa": false,
            "required_roles": [],
        },
    }
}

test_deny_missing_mfa if {
    not authz.allow with input as {
        "subject": {
            "username": "rahul.sharma",
            "account_status": "active",
            "department": "Finance",
            "employment_type": "Full-Time",
            "mfa_verified": false,
            "roles": ["finance-accountant"],
        },
        "resource": {
            "name": "finance-ledger",
            "department": "Finance",
            "sensitivity": "high",
            "requires_mfa": true,
            "required_roles": ["finance-accountant"],
        },
    }
}

test_deny_wrong_department if {
    not authz.allow with input as {
        "subject": {
            "username": "rahul.sharma",
            "account_status": "active",
            "department": "Finance",
            "employment_type": "Full-Time",
            "mfa_verified": true,
            "roles": ["finance-accountant"],
        },
        "resource": {
            "name": "hr-payroll",
            "department": "HR",
            "sensitivity": "high",
            "requires_mfa": true,
            "required_roles": ["hr-manager"],
        },
    }
}
