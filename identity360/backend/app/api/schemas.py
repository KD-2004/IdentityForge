"""Pydantic request and response schemas for Identity360 API."""

from __future__ import annotations

from datetime import date

from pydantic import BaseModel, Field


class EmployeeCreate(BaseModel):
    employee_id: str = Field(pattern=r"^EMP-[0-9]{4}$")
    username: str = Field(min_length=3, max_length=128)
    name: str = Field(min_length=2, max_length=255)
    first_name: str = Field(min_length=1, max_length=128)
    last_name: str = Field(min_length=1, max_length=128)
    email: str = Field(min_length=5, max_length=255)
    department: str = Field(pattern=r"^(IT|Finance|HR|Sales|Operations)$")
    designation: str = Field(min_length=2, max_length=128)
    manager: str | None = None
    manager_id: str | None = None
    employment_type: str = Field(default="Full-Time", pattern=r"^(Full-Time|Contractor|Intern)$")
    joining_date: date | None = None
    location: str = "Bengaluru"
    assigned_roles: list[str] | None = None
    contractor_expiry: date | None = None


class EmployeeUpdate(BaseModel):
    department: str | None = Field(default=None, pattern=r"^(IT|Finance|HR|Sales|Operations)$")
    designation: str | None = None
    manager: str | None = None
    manager_id: str | None = None
    location: str | None = None
    account_status: str | None = Field(default=None, pattern=r"^(active|terminated|dormant|suspended)$")


class MoverRequest(BaseModel):
    employee_id: str
    new_department: str = Field(pattern=r"^(IT|Finance|HR|Sales|Operations)$")
    new_designation: str
    new_manager: str | None = None


class LeaverRequest(BaseModel):
    employee_id: str
    termination_date: date | None = None


class AccessRequestCreate(BaseModel):
    requester_employee_id: str
    target_employee_id: str
    role_id: str
    justification: str = Field(min_length=5)
    duration_minutes: int | None = Field(default=None, ge=5, le=129600)


class ApprovalDecisionRequest(BaseModel):
    decision: str = Field(pattern=r"^(approved|rejected)$")
    decider_employee_id: str
    comment: str = ""


class CertificationCreateRequest(BaseModel):
    name: str
    scope_department: str = "Finance"
    reviewer_employee_id: str = "EMP-0002"
    due_days: int = Field(default=14, ge=1, le=90)


class CertificationItemDecision(BaseModel):
    decision: str = Field(pattern=r"^(certified|revoked)$")
    reviewer: str
    comment: str = ""


class SeedRequest(BaseModel):
    dataset: str = Field(default="20", pattern=r"^(20|500)$")
    sync_ldap: bool = False


class HealthDependency(BaseModel):
    name: str
    healthy: bool
    detail: str
