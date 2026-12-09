import { useEffect, useState } from "react";
import {
  AlertTriangle,
  CheckCircle2,
  ClipboardCheck,
  FileText,
  GitPullRequest,
  RefreshCw,
  Shield,
  Ticket,
  UserCheck,
  Users,
  XCircle,
} from "lucide-react";
import { apiFetch } from "./api";

type Tab =
  | "overview"
  | "inventory"
  | "lifecycle"
  | "roles"
  | "requests"
  | "reconciliation"
  | "certification"
  | "servicedesk"
  | "reports";

interface Metrics {
  total_identities: number;
  connected_resources: number;
  pending_requests: number;
  policy_violations: number;
  orphaned_accounts: number;
  provisioning_success_pct: number;
}

interface Employee {
  employee_id: string;
  username: string;
  name: string;
  email: string;
  department: string;
  designation: string;
  manager: string | null;
  employment_type: string;
  assigned_roles: string[];
  account_status: string;
  location: string;
  mfa_enrolled: boolean;
}

interface LifecycleEvent {
  event_id: string;
  employee_id: string;
  event_type: string;
  correlation_id: string;
  before_state: Record<string, unknown> | null;
  after_state: Record<string, unknown> | null;
  status: string;
  created_at: string;
}

interface AccessRequestItem {
  request_id: string;
  requester_employee_id: string;
  target_employee_id: string;
  role_id: string;
  justification: string;
  status: string;
  sod_violation_detail: string | null;
  glpi_ticket_id: number | null;
  sla_due_at: string | null;
  approvals: {
    approval_id: string;
    stage: number;
    approver_role: string;
    approver_employee_id: string | null;
    decision: string;
  }[];
}

interface CatalogRole {
  role_id: string;
  name: string;
  category: string;
  department: string;
  risk_level: string;
  requires_approval: boolean;
}

interface SecurityPolicy {
  id: string;
  title: string;
  requirement: string;
  enforcement: string;
}

interface Finding {
  finding_id: string;
  rule_id: string;
  severity: string;
  employee_id: string | null;
  title: string;
  detail: string;
  status: string;
  glpi_incident_id: number | null;
}

interface CertCampaign {
  campaign_id: string;
  name: string;
  scope_department: string;
  status: string;
  items: { item_id: string; employee_id: string; role_id: string; decision: string }[];
}

interface AuditItem {
  event_id: string;
  actor: string;
  action: string;
  target: string;
  outcome: string;
  correlation_id: string;
  occurred_at: string;
}

const NAV: { id: Tab; label: string; icon: typeof Users }[] = [
  { id: "overview", label: "Overview", icon: Shield },
  { id: "inventory", label: "Identity Inventory", icon: Users },
  { id: "lifecycle", label: "Lifecycle Events", icon: GitPullRequest },
  { id: "roles", label: "Roles & Policies", icon: UserCheck },
  { id: "requests", label: "Access Requests", icon: ClipboardCheck },
  { id: "reconciliation", label: "Reconciliation", icon: RefreshCw },
  { id: "certification", label: "Certification", icon: CheckCircle2 },
  { id: "servicedesk", label: "Service Desk", icon: Ticket },
  { id: "reports", label: "Reports & Audit", icon: FileText },
];

export function App() {
  const [tab, setTab] = useState<Tab>("overview");
  const [metrics, setMetrics] = useState<Metrics | null>(null);
  const [employees, setEmployees] = useState<Employee[]>([]);
  const [events, setEvents] = useState<LifecycleEvent[]>([]);
  const [requests, setRequests] = useState<AccessRequestItem[]>([]);
  const [roles, setRoles] = useState<CatalogRole[]>([]);
  const [policies, setPolicies] = useState<SecurityPolicy[]>([]);
  const [findings, setFindings] = useState<Finding[]>([]);
  const [campaigns, setCampaigns] = useState<CertCampaign[]>([]);
  const [tickets, setTickets] = useState<{ incident_id: string; title: string; severity: string; status: string }[]>([]);
  const [audits, setAudits] = useState<AuditItem[]>([]);
  const [health, setHealth] = useState<Record<string, { healthy: boolean; detail: string }>>({});
  const [search, setSearch] = useState("");
  const [deptFilter, setDeptFilter] = useState("");
  const [banner, setBanner] = useState<string | null>(null);

  const [reqEmpId, setReqEmpId] = useState("EMP-0006");
  const [reqRoleId, setReqRoleId] = useState("ROLE_FINANCE_PAYMENT_CREATOR");
  const [reqReason, setReqReason] = useState("Quarter-end vendor ledger reconciliation");

  async function refreshAll() {
    try {
      const [m, emp, ev, req, cat, pol, rec, cert, tkt, aud, hlth] = await Promise.all([
        apiFetch<Metrics>("/api/dashboard/metrics"),
        apiFetch<{ items: Employee[] }>(`/api/employees?limit=500${deptFilter ? `&department=${deptFilter}` : ""}${search ? `&search=${encodeURIComponent(search)}` : ""}`),
        apiFetch<{ items: LifecycleEvent[] }>("/api/lifecycle/events"),
        apiFetch<{ items: AccessRequestItem[] }>("/api/access-requests"),
        apiFetch<{ roles: CatalogRole[] }>("/api/catalog"),
        apiFetch<{ policies: SecurityPolicy[] }>("/api/policies"),
        apiFetch<{ items: Finding[] }>("/api/reconciliation"),
        apiFetch<{ campaigns: CertCampaign[] }>("/api/certifications"),
        apiFetch<{ items: { incident_id: string; title: string; severity: string; status: string }[] }>("/api/tickets"),
        apiFetch<{ items: AuditItem[] }>("/api/audit-events"),
        apiFetch<{ dependencies: Record<string, { healthy: boolean; detail: string }> }>("/api/health"),
      ]);
      setMetrics(m);
      setEmployees(emp.items);
      setEvents(ev.items);
      setRequests(req.items);
      setRoles(cat.roles);
      setPolicies(pol.policies);
      setFindings(rec.items);
      setCampaigns(cert.campaigns);
      setTickets(tkt.items);
      setAudits(aud.items);
      setHealth(hlth.dependencies);
    } catch (err) {
      setBanner(`Error loading Identity360 data: ${err instanceof Error ? err.message : String(err)}`);
    }
  }

  useEffect(() => {
    void refreshAll();
  }, [deptFilter]);

  async function runSeed(dataset: "20" | "500") {
    const res = await apiFetch<{ created: number; total_records: number }>("/api/employees/seed", {
      method: "POST",
      body: JSON.stringify({ dataset, sync_ldap: false }),
    });
    setBanner(`Seeded ${res.created} new employees (total repository: ${res.total_records})`);
    await refreshAll();
  }

  async function runReconciliation() {
    const res = await apiFetch<{ checked_hr_identities: number; orphaned_accounts: unknown[]; directory_drifts: unknown[] }>("/api/reconciliation/run", { method: "POST" });
    setBanner(`Reconciled ${res.checked_hr_identities} HR identities: ${res.orphaned_accounts.length} orphaned, ${res.directory_drifts.length} drifts.`);
    await refreshAll();
  }

  async function submitAccessRequest(e: React.FormEvent) {
    e.preventDefault();
    const res = await apiFetch<{ status: string; message?: string }>("/api/access-requests", {
      method: "POST",
      body: JSON.stringify({
        requester_employee_id: reqEmpId,
        target_employee_id: reqEmpId,
        role_id: reqRoleId,
        justification: reqReason,
      }),
    });
    setBanner(`Access request result: ${res.status}${res.message ? ` — ${res.message}` : ""}`);
    await refreshAll();
  }

  async function decideApproval(approvalId: string, decision: "approved" | "rejected") {
    const res = await apiFetch<{ status: string }>(`/api/approvals/${approvalId}/decision`, {
      method: "POST",
      body: JSON.stringify({ decision, decider_employee_id: "EMP-0002", comment: `Reviewed via Identity360 console (${decision})` }),
    });
    setBanner(`Approval decision recorded: ${res.status}`);
    await refreshAll();
  }

  async function triggerCertCampaign() {
    const res = await apiFetch<{ items_created: number }>("/api/certifications", {
      method: "POST",
      body: JSON.stringify({ name: "Quarterly Finance & Privileged Review", scope_department: "Finance", reviewer_employee_id: "EMP-0002", due_days: 14 }),
    });
    setBanner(`Created certification campaign with ${res.items_created} review items.`);
    await refreshAll();
  }

  async function decideCertItem(itemId: string, decision: "certified" | "revoked") {
    await apiFetch(`/api/certifications/items/${itemId}/decide`, {
      method: "POST",
      body: JSON.stringify({ decision, reviewer: "EMP-0002", comment: `Console review: ${decision}` }),
    });
    setBanner(`Certification item marked ${decision}.`);
    await refreshAll();
  }

  async function triggerLeaver(empId: string) {
    const res = await apiFetch<{ status: string; username: string }>("/api/lifecycle/leaver", {
      method: "POST",
      body: JSON.stringify({ employee_id: empId }),
    });
    setBanner(`Offboarded ${res.username} (${empId}): ${res.status}`);
    await refreshAll();
  }

  return (
    <div className="min-h-screen flex bg-slate-950 text-slate-100">
      <aside className="w-64 border-r border-slate-800 bg-slate-900/70 p-4 flex flex-col gap-2">
        <div className="px-2 py-3 border-b border-slate-800 mb-2">
          <div className="text-xs uppercase tracking-wider text-indigo-400 font-semibold">Nexora Technologies</div>
          <div className="text-lg font-bold text-white">Identity360 IGA</div>
          <div className="text-xs text-slate-400">Governance &amp; JML Console</div>
        </div>
        {NAV.map((item) => {
          const Icon = item.icon;
          const active = tab === item.id;
          return (
            <button
              key={item.id}
              onClick={() => setTab(item.id)}
              className={`flex items-center gap-2.5 px-3 py-2 rounded-lg text-sm font-medium transition ${
                active ? "bg-indigo-600 text-white" : "text-slate-300 hover:bg-slate-800"
              }`}
            >
              <Icon className="w-4 h-4" />
              {item.label}
            </button>
          );
        })}
      </aside>

      <main className="flex-1 p-6 overflow-y-auto">
        <header className="flex flex-wrap items-center justify-between gap-4 mb-6">
          <div>
            <h1 className="text-2xl font-bold text-white">
              {NAV.find((n) => n.id === tab)?.label}
            </h1>
            <p className="text-sm text-slate-400">
              Live metrics from midPoint, Samba AD, GLPI, and Identity360 PostgreSQL
            </p>
          </div>
          <div className="flex gap-2">
            <button onClick={() => void runSeed("20")} className="px-3 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-xs font-medium">
              Seed 20 Smoke
            </button>
            <button onClick={() => void runSeed("500")} className="px-3 py-1.5 rounded-lg bg-indigo-600 hover:bg-indigo-500 text-xs font-medium">
              Load 500 Employees
            </button>
            <button onClick={() => void refreshAll()} className="px-3 py-1.5 rounded-lg border border-slate-700 hover:bg-slate-800 text-xs font-medium">
              Refresh
            </button>
          </div>
        </header>

        {banner && (
          <div className="mb-4 rounded-lg border border-indigo-500/40 bg-indigo-950/60 px-4 py-2.5 text-sm text-indigo-200 flex justify-between">
            <span>{banner}</span>
            <button onClick={() => setBanner(null)} className="text-indigo-400 hover:text-white">Dismiss</button>
          </div>
        )}

        {tab === "overview" && (
          <div className="space-y-6">
            <div className="grid grid-cols-2 lg:grid-cols-6 gap-4">
              {[
                { label: "Total Identities", value: metrics?.total_identities ?? 0 },
                { label: "Connected Resources", value: metrics?.connected_resources ?? 0 },
                { label: "Pending Requests", value: metrics?.pending_requests ?? 0 },
                { label: "Policy Violations", value: metrics?.policy_violations ?? 0 },
                { label: "Orphaned Accounts", value: metrics?.orphaned_accounts ?? 0 },
                { label: "Provisioning Success", value: `${metrics?.provisioning_success_pct ?? 100}%` },
              ].map((card) => (
                <div key={card.label} className="rounded-xl border border-slate-800 bg-slate-900 p-4">
                  <div className="text-xs text-slate-400">{card.label}</div>
                  <div className="text-2xl font-bold text-white mt-1">{card.value}</div>
                </div>
              ))}
            </div>

            <div className="grid md:grid-cols-2 gap-4">
              <div className="rounded-xl border border-slate-800 bg-slate-900 p-4">
                <h2 className="text-sm font-semibold text-white mb-3">Connected System Health</h2>
                <div className="space-y-2">
                  {Object.entries(health).map(([name, info]) => (
                    <div key={name} className="flex items-center justify-between rounded-lg bg-slate-950/70 px-3 py-2 text-sm">
                      <span className="font-medium capitalize">{name.replace("_", " ")}</span>
                      <span className={`inline-flex items-center gap-1 text-xs ${info.healthy ? "text-emerald-400" : "text-amber-400"}`}>
                        {info.healthy ? <CheckCircle2 className="w-3.5 h-3.5" /> : <AlertTriangle className="w-3.5 h-3.5" />}
                        {info.detail}
                      </span>
                    </div>
                  ))}
                </div>
              </div>
              <div className="rounded-xl border border-slate-800 bg-slate-900 p-4">
                <h2 className="text-sm font-semibold text-white mb-3">Quick Governance Operations</h2>
                <div className="flex flex-wrap gap-2">
                  <button onClick={() => void runReconciliation()} className="px-3 py-2 rounded-lg bg-emerald-700 hover:bg-emerald-600 text-xs font-medium">
                    Run Samba AD Reconciliation
                  </button>
                  <button onClick={() => void triggerCertCampaign()} className="px-3 py-2 rounded-lg bg-amber-700 hover:bg-amber-600 text-xs font-medium">
                    Launch Finance Access Review
                  </button>
                </div>
              </div>
            </div>
          </div>
        )}

        {tab === "inventory" && (
          <div className="space-y-4">
            <div className="flex flex-wrap gap-3">
              <input
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                placeholder="Search ID, username, name..."
                className="rounded-lg border border-slate-700 bg-slate-900 px-3 py-2 text-sm w-64"
              />
              <select
                value={deptFilter}
                onChange={(e) => setDeptFilter(e.target.value)}
                className="rounded-lg border border-slate-700 bg-slate-900 px-3 py-2 text-sm"
              >
                <option value="">All Departments</option>
                {["IT", "Finance", "HR", "Sales", "Operations"].map((d) => (
                  <option key={d} value={d}>{d}</option>
                ))}
              </select>
              <button onClick={() => void refreshAll()} className="px-3 py-2 rounded-lg bg-indigo-600 text-sm">Filter</button>
            </div>
            <div className="rounded-xl border border-slate-800 bg-slate-900 overflow-x-auto">
              <table className="w-full text-left text-sm">
                <thead className="border-b border-slate-800 text-xs uppercase text-slate-400">
                  <tr>
                    <th className="p-3">ID</th>
                    <th className="p-3">Employee</th>
                    <th className="p-3">Department</th>
                    <th className="p-3">Type</th>
                    <th className="p-3">Roles</th>
                    <th className="p-3">Status</th>
                    <th className="p-3">Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800">
                  {employees.slice(0, 100).map((e) => (
                    <tr key={e.employee_id} className="hover:bg-slate-800/40">
                      <td className="p-3 font-mono text-xs">{e.employee_id}</td>
                      <td className="p-3">
                        <div className="font-medium text-white">{e.name}</div>
                        <div className="text-xs text-slate-400">{e.username} · {e.designation}</div>
                      </td>
                      <td className="p-3">{e.department}</td>
                      <td className="p-3 text-xs">{e.employment_type}</td>
                      <td className="p-3 text-xs font-mono text-indigo-300">{e.assigned_roles.join(", ") || "—"}</td>
                      <td className="p-3">
                        <span className={`px-2 py-0.5 rounded-full text-xs ${e.account_status === "active" ? "bg-emerald-950 text-emerald-300" : "bg-rose-950 text-rose-300"}`}>
                          {e.account_status}
                        </span>
                      </td>
                      <td className="p-3">
                        {e.account_status === "active" && (
                          <button onClick={() => void triggerLeaver(e.employee_id)} className="text-xs text-rose-400 hover:underline">
                            Terminate
                          </button>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        )}

        {tab === "lifecycle" && (
          <div className="rounded-xl border border-slate-800 bg-slate-900 overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="border-b border-slate-800 text-xs uppercase text-slate-400">
                <tr>
                  <th className="p-3">Employee</th>
                  <th className="p-3">Event</th>
                  <th className="p-3">Status</th>
                  <th className="p-3">Before</th>
                  <th className="p-3">After</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800">
                {events.map((ev) => (
                  <tr key={ev.event_id}>
                    <td className="p-3 font-mono text-xs">{ev.employee_id}</td>
                    <td className="p-3 uppercase text-xs font-semibold">{ev.event_type}</td>
                    <td className="p-3 text-xs">{ev.status}</td>
                    <td className="p-3 text-xs font-mono text-slate-400">{JSON.stringify(ev.before_state)}</td>
                    <td className="p-3 text-xs font-mono text-emerald-300">{JSON.stringify(ev.after_state)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        {tab === "roles" && (
          <div className="grid lg:grid-cols-2 gap-6">
            <div className="rounded-xl border border-slate-800 bg-slate-900 p-4">
              <h2 className="text-sm font-semibold mb-3">Enterprise Role Catalog</h2>
              <div className="space-y-2">
                {roles.map((r) => (
                  <div key={r.role_id} className="rounded-lg border border-slate-800 p-3 flex justify-between">
                    <div>
                      <div className="font-mono text-xs text-indigo-300">{r.role_id}</div>
                      <div className="text-sm font-medium">{r.name}</div>
                    </div>
                    <div className="text-right text-xs">
                      <div className="uppercase">{r.risk_level}</div>
                      <div className="text-slate-400">{r.requires_approval ? "Approval Required" : "Birthright"}</div>
                    </div>
                  </div>
                ))}
              </div>
            </div>
            <div className="rounded-xl border border-slate-800 bg-slate-900 p-4">
              <h2 className="text-sm font-semibold mb-3">Governance Policies (POL-001 – POL-010)</h2>
              <div className="space-y-2">
                {policies.map((p) => (
                  <div key={p.id} className="rounded-lg border border-slate-800 p-3">
                    <div className="text-xs font-mono text-amber-300">{p.id} · {p.enforcement}</div>
                    <div className="text-sm font-medium text-white">{p.title}</div>
                    <div className="text-xs text-slate-400">{p.requirement}</div>
                  </div>
                ))}
              </div>
            </div>
          </div>
        )}

        {tab === "requests" && (
          <div className="space-y-6">
            <form onSubmit={(e) => void submitAccessRequest(e)} className="rounded-xl border border-slate-800 bg-slate-900 p-4 grid md:grid-cols-4 gap-3 items-end">
              <div>
                <label className="block text-xs text-slate-400 mb-1">Employee ID</label>
                <input value={reqEmpId} onChange={(e) => setReqEmpId(e.target.value)} className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm" />
              </div>
              <div>
                <label className="block text-xs text-slate-400 mb-1">Requested Role</label>
                <select value={reqRoleId} onChange={(e) => setReqRoleId(e.target.value)} className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm">
                  {roles.map((r) => (
                    <option key={r.role_id} value={r.role_id}>{r.role_id}</option>
                  ))}
                </select>
              </div>
              <div>
                <label className="block text-xs text-slate-400 mb-1">Business Justification</label>
                <input value={reqReason} onChange={(e) => setReqReason(e.target.value)} className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm" />
              </div>
              <button type="submit" className="rounded-lg bg-indigo-600 hover:bg-indigo-500 px-4 py-2 text-sm font-medium">
                Submit Request
              </button>
            </form>

            <div className="space-y-3">
              {requests.map((r) => (
                <div key={r.request_id} className="rounded-xl border border-slate-800 bg-slate-900 p-4">
                  <div className="flex flex-wrap justify-between gap-2">
                    <div>
                      <span className="font-mono text-xs text-indigo-300">{r.target_employee_id}</span>
                      <span className="mx-2 text-slate-500">→</span>
                      <span className="font-mono text-sm font-semibold text-white">{r.role_id}</span>
                      <p className="text-xs text-slate-400 mt-1">{r.justification}</p>
                      {r.sod_violation_detail && (
                        <p className="text-xs text-rose-400 mt-1 flex items-center gap-1">
                          <XCircle className="w-3.5 h-3.5" /> {r.sod_violation_detail}
                        </p>
                      )}
                    </div>
                    <span className="text-xs uppercase px-2 py-1 h-fit rounded bg-slate-800">{r.status}</span>
                  </div>
                  {r.approvals.length > 0 && (
                    <div className="mt-3 flex flex-wrap gap-2">
                      {r.approvals.map((a) => (
                        <div key={a.approval_id} className="flex items-center gap-2 rounded-lg border border-slate-700 px-3 py-1.5 text-xs">
                          <span>Stage {a.stage} ({a.approver_role}): <b>{a.decision}</b></span>
                          {a.decision === "pending" && (
                            <>
                              <button onClick={() => void decideApproval(a.approval_id, "approved")} className="text-emerald-400 hover:underline">Approve</button>
                              <button onClick={() => void decideApproval(a.approval_id, "rejected")} className="text-rose-400 hover:underline">Reject</button>
                            </>
                          )}
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              ))}
            </div>
          </div>
        )}

        {tab === "reconciliation" && (
          <div className="space-y-4">
            <button onClick={() => void runReconciliation()} className="px-4 py-2 rounded-lg bg-emerald-700 hover:bg-emerald-600 text-sm font-medium">
              Execute Reconciliation Sweep
            </button>
            <div className="space-y-2">
              {findings.map((f) => (
                <div key={f.finding_id} className="rounded-xl border border-slate-800 bg-slate-900 p-4">
                  <div className="flex justify-between text-xs text-amber-300 font-mono">
                    <span>{f.rule_id} · {f.severity.toUpperCase()}</span>
                    <span>{f.status}</span>
                  </div>
                  <div className="text-sm font-semibold text-white mt-1">{f.title}</div>
                  <div className="text-xs text-slate-400 mt-1">{f.detail}</div>
                </div>
              ))}
            </div>
          </div>
        )}

        {tab === "certification" && (
          <div className="space-y-4">
            <button onClick={() => void triggerCertCampaign()} className="px-4 py-2 rounded-lg bg-indigo-600 hover:bg-indigo-500 text-sm font-medium">
              Create Finance Access Review
            </button>
            {campaigns.map((c) => (
              <div key={c.campaign_id} className="rounded-xl border border-slate-800 bg-slate-900 p-4 space-y-2">
                <div className="flex justify-between">
                  <div className="font-semibold text-white">{c.name}</div>
                  <span className="text-xs uppercase px-2 py-0.5 rounded bg-slate-800">{c.status}</span>
                </div>
                {c.items.slice(0, 20).map((it) => (
                  <div key={it.item_id} className="flex items-center justify-between text-xs border-t border-slate-800 pt-2">
                    <span className="font-mono">{it.employee_id} — {it.role_id} ({it.decision})</span>
                    {it.decision === "pending" && (
                      <div className="flex gap-3">
                        <button onClick={() => void decideCertItem(it.item_id, "certified")} className="text-emerald-400 hover:underline">Certify</button>
                        <button onClick={() => void decideCertItem(it.item_id, "revoked")} className="text-rose-400 hover:underline">Revoke</button>
                      </div>
                    )}
                  </div>
                ))}
              </div>
            ))}
          </div>
        )}

        {tab === "servicedesk" && (
          <div className="space-y-2">
            {tickets.map((t) => (
              <div key={t.incident_id} className="rounded-xl border border-slate-800 bg-slate-900 p-4 flex justify-between">
                <div>
                  <div className="text-sm font-medium text-white">{t.title}</div>
                  <div className="text-xs text-slate-400">Severity: {t.severity}</div>
                </div>
                <span className="text-xs uppercase px-2 py-1 h-fit rounded bg-slate-800">{t.status}</span>
              </div>
            ))}
          </div>
        )}

        {tab === "reports" && (
          <div className="rounded-xl border border-slate-800 bg-slate-900 overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="border-b border-slate-800 text-slate-400 uppercase">
                <tr>
                  <th className="p-3">Time</th>
                  <th className="p-3">Actor</th>
                  <th className="p-3">Action</th>
                  <th className="p-3">Target</th>
                  <th className="p-3">Outcome</th>
                  <th className="p-3">Correlation ID</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800">
                {audits.map((a) => (
                  <tr key={a.event_id}>
                    <td className="p-3 font-mono">{a.occurred_at.slice(0, 19)}</td>
                    <td className="p-3">{a.actor}</td>
                    <td className="p-3 font-mono text-indigo-300">{a.action}</td>
                    <td className="p-3 font-mono">{a.target}</td>
                    <td className="p-3">{a.outcome}</td>
                    <td className="p-3 font-mono text-slate-500">{a.correlation_id}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </main>
    </div>
  );
}
