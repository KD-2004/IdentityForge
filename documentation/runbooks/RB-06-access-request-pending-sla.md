# RB-06: Access Request Remains Pending Beyond SLA

## Problem Description
An employee's access request stays `pending` past `sla_due_at` without manager or owner decision.

## Business Impact
Project delivery delay and SLA breach (`I22`).

## Diagnostic Process
1. Query `GET /api/access-requests` and compare `sla_due_at` with current UTC time.
2. Inspect `approvals` stages to see which approver (`manager` vs `role_owner`) has `decision = pending`.
3. Verify Mailpit (`http://localhost:8025`) delivered the approval notification email.

## Root Cause
Approver unavailable/OOTO, missing manager assignment on employee record, or broken SMTP notification delivery.

## Resolution
1. Escalate in GLPI ticket (`glpi_ticket_id`) to backup department manager or security owner.
2. Record decision via `POST /api/approvals/{approval_id}/decision`.

## Verification
- Confirm request status transitions to `approved` or `rejected` and downstream provisioning executes if approved.

## Preventive Controls
- Automated SLA warning escalation and mandatory `manager_id` population during HR Joiner.

## Incident Closure
Close GLPI request ticket once approval decision and provisioning complete.
