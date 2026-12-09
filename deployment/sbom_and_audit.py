"""Generates Software Bill of Materials (SBOM) and checks workspace for secret hygiene."""

from __future__ import annotations

import json
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "reports"

SECRET_PATTERNS = [
    re.compile(r"-----BEGIN (RSA|EC|OPENSSH) PRIVATE KEY-----"),
    re.compile(r"ghp_[A-Za-z0-9]{20,}"),
    re.compile(r"AKIA[0-9A-Z]{16}"),
]


def generate_python_sbom() -> list[dict[str, str]]:
    out = subprocess.check_output([sys.executable, "-m", "pip", "list", "--format=json"], text=True)
    return json.loads(out)


def generate_npm_sbom() -> dict[str, dict[str, str]]:
    sbom: dict[str, dict[str, str]] = {}
    for proj in ("identity360", "zerotrust-iam", "privilegeguard", "master-dashboard"):
        pkg = ROOT / proj / "frontend" / "package.json"
        if pkg.exists():
            data = json.loads(pkg.read_text(encoding="utf-8"))
            sbom[proj] = {
                **data.get("dependencies", {}),
                **data.get("devDependencies", {}),
            }
    return sbom


def scan_for_leaked_secrets() -> list[str]:
    findings: list[str] = []
    skip_dirs = {".git", ".venv", "node_modules", "dist", "out", "backups", "__pycache__"}
    for p in ROOT.rglob("*"):
        if not p.is_file():
            continue
        if any(part in skip_dirs for part in p.parts):
            continue
        if p.name in {".env", "nexora-root-ca.key", "nexora-wildcard.key"}:
            continue
        if p.suffix.lower() not in {".py", ".ts", ".tsx", ".json", ".yml", ".yaml", ".md", ".sh", ".ps1", ".xml", ".rego", ".hcl"}:
            continue
        text = p.read_text(encoding="utf-8", errors="ignore")
        for pat in SECRET_PATTERNS:
            if pat.search(text):
                findings.append(f"{p.relative_to(ROOT)} matched {pat.pattern}")
    return findings


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    leaks = scan_for_leaked_secrets()
    sbom = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "organization": "Nexora Technologies",
        "python_packages": generate_python_sbom(),
        "npm_packages": generate_npm_sbom(),
        "secret_scan_clean": len(leaks) == 0,
        "secret_scan_findings": leaks,
    }
    out_file = OUT_DIR / "sbom-and-security-scan.json"
    out_file.write_text(json.dumps(sbom, indent=2), encoding="utf-8")
    print(f"SBOM written to {out_file}; py_pkgs={len(sbom['python_packages'])}; secret_scan_clean={sbom['secret_scan_clean']}")
    return 0 if not leaks else 1


if __name__ == "__main__":
    raise SystemExit(main())
