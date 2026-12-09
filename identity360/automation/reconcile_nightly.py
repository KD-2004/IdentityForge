"""Nightly reconciliation and temporary role expiration automation runners."""

from __future__ import annotations

import os

import httpx


def main() -> None:
    api = os.getenv("IDENTITY360_API_URL", "http://localhost:8001")
    token = httpx.post(
        f"{api}/api/auth/dev-token",
        params={"username": "nightly-cron", "role": "iga-admin"},
        timeout=5.0,
    ).json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    exp = httpx.post(f"{api}/api/expiry/sweep", headers=headers, timeout=15.0)
    exp.raise_for_status()
    rec = httpx.post(f"{api}/api/reconciliation/run", headers=headers, timeout=30.0)
    rec.raise_for_status()
    print({"expiry": exp.json(), "reconciliation": rec.json()})


if __name__ == "__main__":
    main()
