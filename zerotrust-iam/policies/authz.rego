package nexora.authz

import rego.v1

# Default deny — Zero Trust explicit verification (POL-002 / ZeroTrust)
default allow := false

# Deny reasons for audit & observability
deny_reasons contains msg if {
    input.subject.account_status != "active"
    msg := sprintf("Account status '%s' is not active (POL-002)", [input.subject.account_status])
}

deny_reasons contains msg if {
    input.resource.requires_mfa == true
    not input.subject.mfa_verified
    msg := "MFA verification (AMR/ACR) is required for this resource"
}

deny_reasons contains msg if {
    input.subject.employment_type == "Contractor"
    input.resource.sensitivity == "critical"
    msg := "Contractors cannot access critical sensitivity resources (POL-005)"
}

deny_reasons contains msg if {
    input.resource.department != "ALL"
    input.subject.department != input.resource.department
    not ("ROLE_IT_SYSADMIN" in input.subject.roles)
    not ("it-sysadmin" in input.subject.roles)
    msg := sprintf("Department '%s' lacks access to '%s' resource", [input.subject.department, input.resource.department])
}

deny_reasons contains msg if {
    count(input.resource.required_roles) > 0
    not any_required_role_present
    msg := sprintf("Missing required role from %v", [input.resource.required_roles])
}

any_required_role_present if {
    some role in input.resource.required_roles
    role in input.subject.roles
}

# Allow only when zero deny reasons exist and user is active
allow if {
    input.subject.account_status == "active"
    count(deny_reasons) == 0
}

decision := {
    "allow": allow,
    "reasons": deny_reasons,
    "policy_version": "1.0.0",
}
