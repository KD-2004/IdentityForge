"""Central audit trail and role-catalog/policy loader for Identity360."""

from __future__ import annotations

import json
from typing import Any

from app.core.config import get_settings
from app.core.logging import correlation_id_ctx, redact_dict
from app.db.models import AuditEventModel, RoleModel
from sqlalchemy.orm import Session


def record_audit(
    db: Session,
    *,
    actor: str,
    action: str,
    target: str,
    outcome: str,
    metadata: dict[str, Any] | None = None,
    correlation_id: str | None = None,
) -> AuditEventModel:
    ev = AuditEventModel(
        service="identity360",
        correlation_id=correlation_id or correlation_id_ctx.get(),
        actor=actor,
        action=action,
        target=target,
        outcome=outcome,
        metadata_json=redact_dict(metadata or {}),
    )
    db.add(ev)
    db.flush()
    return ev


def load_role_catalog() -> dict[str, Any]:
    path = get_settings().shared_data_root / "role-catalog" / "roles.json"
    return json.loads(path.read_text(encoding="utf-8"))


def load_policies() -> dict[str, Any]:
    path = get_settings().shared_data_root / "security-policies" / "policies.json"
    return json.loads(path.read_text(encoding="utf-8"))


def ensure_roles_seeded(db: Session) -> None:
    catalog = load_role_catalog()
    for role in catalog["roles"]:
        existing = db.get(RoleModel, role["role_id"])
        if not existing:
            db.add(
                RoleModel(
                    role_id=role["role_id"],
                    name=role["name"],
                    category=role["category"],
                    department=role["department"],
                    risk_level=role["risk_level"],
                    requires_approval=role["requires_approval"],
                    ad_group=role.get("ad_group"),
                    keycloak_role=role.get("keycloak_role"),
                    midpoint_oid=role.get("midpoint_oid"),
                )
            )
    db.commit()
