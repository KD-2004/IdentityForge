"""Deterministic synthetic employee generator for Nexora Technologies.

Generates 500 synthetic employees matching the exact department quotas:
  IT: 100 | Finance: 75 | HR: 50 | Sales: 125 | Operations: 150 (Total: 500)
Also emits a balanced 20-employee smoke dataset (4 per department) including
canonical demo personas (Rahul Sharma, Priya Nair, Vikram Patel, Ananya Rao, Arjun Mehta).
"""

from __future__ import annotations

import csv
import json
import random
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any

OUT_DIR = Path(__file__).resolve().parent

DEPT_QUOTAS: dict[str, int] = {
    "IT": 100,
    "Finance": 75,
    "HR": 50,
    "Sales": 125,
    "Operations": 150,
}

DEPT_DESIGNATIONS: dict[str, list[tuple[str, list[str]]]] = {
    "IT": [
        ("Developer", ["ROLE_EMPLOYEE_STANDARD", "ROLE_IT_DEVELOPER"]),
        ("Senior Developer", ["ROLE_EMPLOYEE_STANDARD", "ROLE_IT_DEVELOPER"]),
        ("System Administrator", ["ROLE_EMPLOYEE_STANDARD", "ROLE_IT_SYSADMIN"]),
        ("IAM Engineer", ["ROLE_EMPLOYEE_STANDARD", "ROLE_IT_DEVELOPER", "ROLE_PAM_ADMIN_JIT"]),
        ("DevOps Engineer", ["ROLE_EMPLOYEE_STANDARD", "ROLE_IT_DEVELOPER"]),
    ],
    "Finance": [
        ("Accountant", ["ROLE_EMPLOYEE_STANDARD", "ROLE_FINANCE_ACCOUNTANT"]),
        ("Financial Analyst", ["ROLE_EMPLOYEE_STANDARD", "ROLE_FINANCE_ACCOUNTANT"]),
        ("Payment Specialist", ["ROLE_EMPLOYEE_STANDARD", "ROLE_FINANCE_ACCOUNTANT", "ROLE_FINANCE_PAYMENT_CREATOR"]),
        ("Payment Approver", ["ROLE_EMPLOYEE_STANDARD", "ROLE_FINANCE_ACCOUNTANT", "ROLE_FINANCE_PAYMENT_APPROVER"]),
        ("Finance Manager", ["ROLE_EMPLOYEE_STANDARD", "ROLE_FINANCE_ACCOUNTANT", "ROLE_FINANCE_PAYMENT_APPROVER"]),
    ],
    "HR": [
        ("HR Executive", ["ROLE_EMPLOYEE_STANDARD", "ROLE_HR_EXECUTIVE"]),
        ("Talent Specialist", ["ROLE_EMPLOYEE_STANDARD", "ROLE_HR_EXECUTIVE"]),
        ("Payroll Coordinator", ["ROLE_EMPLOYEE_STANDARD", "ROLE_HR_EXECUTIVE"]),
        ("HR Manager", ["ROLE_EMPLOYEE_STANDARD", "ROLE_HR_EXECUTIVE", "ROLE_HR_MANAGER"]),
    ],
    "Sales": [
        ("Sales Executive", ["ROLE_EMPLOYEE_STANDARD", "ROLE_SALES_EXECUTIVE"]),
        ("Account Executive", ["ROLE_EMPLOYEE_STANDARD", "ROLE_SALES_EXECUTIVE"]),
        ("Solutions Consultant", ["ROLE_EMPLOYEE_STANDARD", "ROLE_SALES_EXECUTIVE"]),
        ("Sales Manager", ["ROLE_EMPLOYEE_STANDARD", "ROLE_SALES_EXECUTIVE", "ROLE_SALES_MANAGER"]),
    ],
    "Operations": [
        ("Operator", ["ROLE_EMPLOYEE_STANDARD", "ROLE_OPS_OPERATOR"]),
        ("Logistics Analyst", ["ROLE_EMPLOYEE_STANDARD", "ROLE_OPS_OPERATOR"]),
        ("Shift Supervisor", ["ROLE_EMPLOYEE_STANDARD", "ROLE_OPS_OPERATOR"]),
        ("Operations Manager", ["ROLE_EMPLOYEE_STANDARD", "ROLE_OPS_OPERATOR", "ROLE_OPS_MANAGER"]),
    ],
}

FIRST_NAMES = [
    "Aarav", "Aditi", "Akash", "Alok", "Amit", "Amrita", "Ananya", "Anil", "Anjali", "Ankit",
    "Arjun", "Arvind", "Asha", "Ashwin", "Bhavna", "Chetan", "Deepak", "Deepika", "Dev", "Divya",
    "Farhan", "Gaurav", "Geeta", "Harish", "Harsh", "Isha", "Jatin", "Jyoti", "Kabir", "Kajal",
    "Karan", "Kavita", "Kiran", "Komal", "Kunal", "Lakshmi", "Madhav", "Manish", "Meera", "Mohit",
    "Nandini", "Neha", "Nikhil", "Nisha", "Nitin", "Pallavi", "Pankaj", "Pooja", "Pranav", "Prashant",
    "Priya", "Rahul", "Rajesh", "Rakesh", "Rashi", "Rohan", "Rohit", "Ruchi", "Sagar", "Sahil",
    "Sameer", "Sandeep", "Sanjay", "Shalini", "Shreya", "Siddharth", "Simran", "Sneha", "Sonia", "Suresh",
    "Swati", "Tanvi", "Tarun", "Uday", "Vaibhav", "Varun", "Vidya", "Vikram", "Vinay", "Vivek",
]

LAST_NAMES = [
    "Agarwal", "Banerjee", "Bhat", "Bhattacharya", "Chandra", "Chauhan", "Chopra", "Das", "Desai", "Deshmukh",
    "Dixit", "Dutta", "Garg", "Ghosh", "Goyal", "Gupta", "Iyer", "Jain", "Joshi", "Kapoor",
    "Kulkarni", "Kumar", "Malhotra", "Mehta", "Mishra", "Mukherjee", "Nair", "Nambiar", "Nayak", "Pandey",
    "Patel", "Pillai", "Prasad", "Rao", "Reddy", "Roy", "Saxena", "Sen", "Sethi", "Shah",
    "Sharma", "Shetty", "Shukla", "Singh", "Sinha", "Srivastava", "Subramanian", "Tiwari", "Trivedi", "Verma",
]

LOCATIONS = ["Bengaluru", "Mumbai", "Hyderabad", "Pune", "Delhi NCR"]

# Canonical managers (indices 0..4 become EMP-0001..EMP-0005)
CANONICAL_LEADERS: list[dict[str, Any]] = [
    {
        "first_name": "Arjun",
        "last_name": "Mehta",
        "username": "arjun.mehta",
        "department": "IT",
        "designation": "System Administrator",
        "roles": ["ROLE_EMPLOYEE_STANDARD", "ROLE_IT_SYSADMIN"],
        "location": "Bengaluru",
        "mfa_enrolled": True,
    },
    {
        "first_name": "Priya",
        "last_name": "Nair",
        "username": "priya.nair",
        "department": "Finance",
        "designation": "Finance Manager",
        "roles": ["ROLE_EMPLOYEE_STANDARD", "ROLE_FINANCE_ACCOUNTANT", "ROLE_FINANCE_PAYMENT_APPROVER"],
        "location": "Mumbai",
        "mfa_enrolled": True,
    },
    {
        "first_name": "Ananya",
        "last_name": "Rao",
        "username": "ananya.rao",
        "department": "HR",
        "designation": "HR Manager",
        "roles": ["ROLE_EMPLOYEE_STANDARD", "ROLE_HR_EXECUTIVE", "ROLE_HR_MANAGER"],
        "location": "Bengaluru",
        "mfa_enrolled": True,
    },
    {
        "first_name": "Karan",
        "last_name": "Kapoor",
        "username": "karan.kapoor",
        "department": "Sales",
        "designation": "Sales Manager",
        "roles": ["ROLE_EMPLOYEE_STANDARD", "ROLE_SALES_EXECUTIVE", "ROLE_SALES_MANAGER"],
        "location": "Delhi NCR",
        "mfa_enrolled": True,
    },
    {
        "first_name": "Suresh",
        "last_name": "Kulkarni",
        "username": "suresh.kulkarni",
        "department": "Operations",
        "designation": "Operations Manager",
        "roles": ["ROLE_EMPLOYEE_STANDARD", "ROLE_OPS_OPERATOR", "ROLE_OPS_MANAGER"],
        "location": "Pune",
        "mfa_enrolled": True,
    },
]

CANONICAL_EMPLOYEES: list[dict[str, Any]] = [
    {
        "first_name": "Rahul",
        "last_name": "Sharma",
        "username": "rahul.sharma",
        "department": "Finance",
        "designation": "Accountant",
        "roles": ["ROLE_EMPLOYEE_STANDARD", "ROLE_FINANCE_ACCOUNTANT"],
        "employment_type": "Full-Time",
        "account_status": "active",
        "location": "Mumbai",
        "mfa_enrolled": True,
    },
    {
        "first_name": "Vikram",
        "last_name": "Patel",
        "username": "vikram.patel",
        "department": "IT",
        "designation": "IAM Engineer",
        "roles": ["ROLE_EMPLOYEE_STANDARD", "ROLE_IT_DEVELOPER", "ROLE_PAM_ADMIN_JIT"],
        "employment_type": "Full-Time",
        "account_status": "active",
        "location": "Bengaluru",
        "mfa_enrolled": True,
    },
    {
        "first_name": "Kiran",
        "last_name": "Desai",
        "username": "kiran.desai",
        "department": "IT",
        "designation": "Developer",
        "roles": ["ROLE_CONTRACTOR_LIMITED", "ROLE_IT_DEVELOPER"],
        "employment_type": "Contractor",
        "account_status": "active",
        "location": "Hyderabad",
        "mfa_enrolled": True,
    },
    {
        "first_name": "Sanjay",
        "last_name": "Verma",
        "username": "sanjay.verma",
        "department": "Sales",
        "designation": "Sales Executive",
        "roles": [],
        "employment_type": "Full-Time",
        "account_status": "terminated",
        "location": "Delhi NCR",
        "mfa_enrolled": False,
        "termination_date": "2026-10-15",
    },
    {
        "first_name": "Meera",
        "last_name": "Iyer",
        "username": "meera.iyer",
        "department": "Operations",
        "designation": "Operator",
        "roles": ["ROLE_EMPLOYEE_STANDARD", "ROLE_OPS_OPERATOR"],
        "employment_type": "Full-Time",
        "account_status": "dormant",
        "location": "Pune",
        "mfa_enrolled": False,
    },
]


def generate_employees(seed: int = 20261209) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    rng = random.Random(seed)
    ref_today = date(2026, 12, 9)
    used_usernames: set[str] = set()
    dept_counts_remaining = dict(DEPT_QUOTAS)
    records: list[dict[str, Any]] = []
    dept_manager_map: dict[str, tuple[str, str]] = {}

    def next_emp_id(idx: int) -> str:
        return f"EMP-{idx:04d}"

    def make_unique_username(first: str, last: str) -> str:
        base = f"{first.lower()}.{last.lower()}"
        candidate = base
        suffix = 2
        while candidate in used_usernames:
            candidate = f"{base}{suffix}"
            suffix += 1
        used_usernames.add(candidate)
        return candidate

    # 1. Create canonical department heads EMP-0001..EMP-0005
    for idx, leader in enumerate(CANONICAL_LEADERS, start=1):
        emp_id = next_emp_id(idx)
        uname = leader["username"]
        used_usernames.add(uname)
        dept = leader["department"]
        dept_counts_remaining[dept] -= 1
        dept_manager_map[dept] = (emp_id, uname)
        records.append({
            "employee_id": emp_id,
            "username": uname,
            "name": f"{leader['first_name']} {leader['last_name']}",
            "first_name": leader["first_name"],
            "last_name": leader["last_name"],
            "email": f"{uname}@nexora.test",
            "department": dept,
            "designation": leader["designation"],
            "manager": None,
            "manager_id": None,
            "employment_type": "Full-Time",
            "joining_date": "2022-04-01",
            "termination_date": None,
            "assigned_roles": list(leader["roles"]),
            "account_status": "active",
            "location": leader["location"],
            "mfa_enrolled": leader["mfa_enrolled"],
            "last_login_at": (datetime(2026, 12, 8, 10, 30, tzinfo=timezone.utc) - timedelta(hours=idx)).isoformat(),
            "contractor_expiry": None,
        })

    # 2. Add canonical scenario employees EMP-0006..EMP-0010
    for offset, emp in enumerate(CANONICAL_EMPLOYEES, start=6):
        emp_id = next_emp_id(offset)
        uname = emp["username"]
        used_usernames.add(uname)
        dept = emp["department"]
        dept_counts_remaining[dept] -= 1
        mgr_id, mgr_uname = dept_manager_map[dept]
        status = emp["account_status"]
        term_date = emp.get("termination_date")
        last_login = (
            None
            if status == "terminated"
            else (
                datetime(2026, 7, 1, 9, 0, tzinfo=timezone.utc).isoformat()
                if status == "dormant"
                else datetime(2026, 12, 8, 14, 15, tzinfo=timezone.utc).isoformat()
            )
        )
        records.append({
            "employee_id": emp_id,
            "username": uname,
            "name": f"{emp['first_name']} {emp['last_name']}",
            "first_name": emp["first_name"],
            "last_name": emp["last_name"],
            "email": f"{uname}@nexora.test",
            "department": dept,
            "designation": emp["designation"],
            "manager": mgr_uname,
            "manager_id": mgr_id,
            "employment_type": emp["employment_type"],
            "joining_date": "2024-06-15",
            "termination_date": term_date,
            "assigned_roles": list(emp["roles"]),
            "account_status": status,
            "location": emp["location"],
            "mfa_enrolled": emp["mfa_enrolled"],
            "last_login_at": last_login,
            "contractor_expiry": "2027-02-28" if emp["employment_type"] == "Contractor" else None,
        })

    # 3. Guarantee at least 4 per department in the first 20 employees for smoke testing
    current_idx = len(records) + 1
    first_20_targets = {"IT": 4, "Finance": 4, "HR": 4, "Sales": 4, "Operations": 4}
    first_20_have = {d: sum(1 for r in records if r["department"] == d) for d in DEPT_QUOTAS}

    def build_synthetic_employee(emp_id: str, dept: str, force_active: bool = False) -> dict[str, Any]:
        first = rng.choice(FIRST_NAMES)
        last = rng.choice(LAST_NAMES)
        uname = make_unique_username(first, last)
        desig, base_roles = rng.choice(DEPT_DESIGNATIONS[dept][:-1])  # non-head designations
        mgr_id, mgr_uname = dept_manager_map[dept]
        emp_type = rng.choices(["Full-Time", "Contractor", "Intern"], weights=[84, 12, 4])[0]
        join_days_ago = rng.randint(30, 1400)
        join_date = ref_today - timedelta(days=join_days_ago)

        if force_active:
            status = "active"
        else:
            status = rng.choices(["active", "dormant", "terminated"], weights=[92, 5, 3])[0]

        term_date = None
        roles = list(base_roles)
        if emp_type == "Contractor":
            roles = [r if r != "ROLE_EMPLOYEE_STANDARD" else "ROLE_CONTRACTOR_LIMITED" for r in roles]
            # Never assign standing sysadmin to contractor (POL-005 / SOD-003)
            roles = [r for r in roles if r != "ROLE_IT_SYSADMIN"]

        if status == "terminated":
            term_dt = max(join_date + timedelta(days=15), ref_today - timedelta(days=rng.randint(2, 90)))
            term_date = term_dt.isoformat()
            roles = []
            mfa = False
            last_login = None
        elif status == "dormant":
            mfa = rng.random() < 0.70
            last_login = (datetime.combine(ref_today, datetime.min.time(), tzinfo=timezone.utc) - timedelta(days=rng.randint(95, 220))).isoformat()
        else:
            mfa = rng.random() < 0.96
            last_login = (datetime.combine(ref_today, datetime.min.time(), tzinfo=timezone.utc) - timedelta(hours=rng.randint(1, 120))).isoformat()

        contractor_expiry = (
            (ref_today + timedelta(days=rng.randint(14, 90))).isoformat()
            if emp_type == "Contractor" and status != "terminated"
            else None
        )

        return {
            "employee_id": emp_id,
            "username": uname,
            "name": f"{first} {last}",
            "first_name": first,
            "last_name": last,
            "email": f"{uname}@nexora.test",
            "department": dept,
            "designation": desig,
            "manager": mgr_uname,
            "manager_id": mgr_id,
            "employment_type": emp_type,
            "joining_date": join_date.isoformat(),
            "termination_date": term_date,
            "assigned_roles": roles,
            "account_status": status,
            "location": rng.choice(LOCATIONS),
            "mfa_enrolled": mfa,
            "last_login_at": last_login,
            "contractor_expiry": contractor_expiry,
        }

    for dept, needed in first_20_targets.items():
        while first_20_have[dept] < needed:
            rec = build_synthetic_employee(next_emp_id(current_idx), dept, force_active=True)
            records.append(rec)
            dept_counts_remaining[dept] -= 1
            first_20_have[dept] += 1
            current_idx += 1

    # 4. Fill remaining quota up to 500
    for dept, rem in dept_counts_remaining.items():
        for _ in range(rem):
            rec = build_synthetic_employee(next_emp_id(current_idx), dept)
            records.append(rec)
            current_idx += 1

    assert len(records) == 500, f"Expected 500 records, got {len(records)}"
    smoke_20 = records[:20]
    return smoke_20, records


def write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    fieldnames = [
        "employee_id", "username", "name", "first_name", "last_name", "email",
        "department", "designation", "manager", "manager_id", "employment_type",
        "joining_date", "termination_date", "assigned_roles", "account_status",
        "location", "mfa_enrolled", "last_login_at", "contractor_expiry",
    ]
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            serialized = dict(row)
            serialized["assigned_roles"] = ";".join(row["assigned_roles"])
            writer.writerow(serialized)


def main() -> None:
    smoke_20, all_500 = generate_employees()
    (OUT_DIR / "employees_20.json").write_text(json.dumps(smoke_20, indent=2), encoding="utf-8")
    (OUT_DIR / "employees_500.json").write_text(json.dumps(all_500, indent=2), encoding="utf-8")
    write_csv(OUT_DIR / "employees_20.csv", smoke_20)
    write_csv(OUT_DIR / "employees_500.csv", all_500)

    counts: dict[str, int] = {}
    for emp in all_500:
        counts[emp["department"]] = counts.get(emp["department"], 0) + 1
    print(f"Generated {len(smoke_20)} smoke employees and {len(all_500)} total employees: {counts}")


if __name__ == "__main__":
    main()
