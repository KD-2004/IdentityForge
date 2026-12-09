"""Segregation of Duties (SoD) policy evaluator (I15 / POL-003)."""

from __future__ import annotations

from dataclasses import dataclass

from app.workflows.audit import load_role_catalog


@dataclass(frozen=True)
class SodViolation:
    rule_id: str
    policy_id: str
    name: str
    conflicting_roles: tuple[str, str]
    severity: str
    enforcement: str
    rationale: str


def evaluate_sod(existing_roles: set[str], candidate_role: str | None = None) -> list[SodViolation]:
    catalog = load_role_catalog()
    effective = set(existing_roles)
    if candidate_role:
        effective.add(candidate_role)

    violations: list[SodViolation] = []
    for rule in catalog.get("sod_conflicts", []):
        role_a = rule["role_a"]
        role_b = rule["role_b"]
        if role_a in effective and role_b in effective:
            violations.append(
                SodViolation(
                    rule_id=rule["rule_id"],
                    policy_id=rule["policy_id"],
                    name=rule["name"],
                    conflicting_roles=(role_a, role_b),
                    severity=rule["severity"],
                    enforcement=rule["enforcement"],
                    rationale=rule["rationale"],
                )
            )
    return violations
