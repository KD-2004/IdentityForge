"""Synthetic Authoritative HR Feed Simulator for Nexora Technologies.

Clearly documented synthetic HR source driving Identity360 Joiner, Mover, and Leaver events.
Supports batch loading (20-employee smoke test or 500-employee enterprise roster) and single HR events.
"""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
from typing import Any

import httpx

SHARED_DATA = Path(__file__).resolve().parents[2] / "shared" / "employee-data"


def get_auth_headers(base_url: str) -> dict[str, str]:
    resp = httpx.post(f"{base_url}/api/auth/dev-token", params={"username": "hr-feed", "role": "hr-manager"}, timeout=5.0)
    resp.raise_for_status()
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


def seed_batch(base_url: str, dataset: str = "20") -> dict[str, Any]:
    headers = get_auth_headers(base_url)
    resp = httpx.post(f"{base_url}/api/employees/seed", json={"dataset": dataset, "sync_ldap": False}, headers=headers, timeout=30.0)
    resp.raise_for_status()
    return resp.json()


def emit_hr_event(base_url: str, event: str, payload: dict[str, Any]) -> dict[str, Any]:
    headers = get_auth_headers(base_url)
    resp = httpx.post(f"{base_url}/api/lifecycle/{event}", json=payload, headers=headers, timeout=15.0)
    resp.raise_for_status()
    return resp.json()


def main() -> None:
    parser = argparse.ArgumentParser(description="Nexora Synthetic HR System Feed")
    parser.add_argument("--api", default=os.getenv("IDENTITY360_API_URL", "http://localhost:8001"))
    parser.add_argument("--seed", choices=["20", "500"], help="Seed batch dataset")
    args = parser.parse_args()

    if args.seed:
        print(json.dumps(seed_batch(args.api, args.seed), indent=2))
    else:
        sample = json.loads((SHARED_DATA / "employees_20.json").read_text(encoding="utf-8"))[:2]
        print(json.dumps({"sample_employees": sample}, indent=2))


if __name__ == "__main__":
    main()
