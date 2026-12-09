import { useEffect, useState } from "react";
import {
  Activity,
  CheckCircle2,
  ExternalLink,
  FileCheck2,
  Lock,
  Search,
  Shield,
  ShieldAlert,
  Users,
} from "lucide-react";

interface Overview {
  total_identities: number;
  connected_systems: number;
  pending_requests: number;
  privileged_accounts: number;
  mfa_coverage_pct: number;
  security_findings: number;
  lifecycle_activity: {
    event_id: string;
    employee_id: string;
    event_type: string;
    status: string;
    created_at: string;
  }[];
  platform_health: Record<string, { status?: string; dependencies?: Record<string, { healthy: boolean; detail: string }> }>;
}

const BASE = import.meta.env.VITE_API_BASE ?? "";

export function App() {
  const [overview, setOverview] = useState<Overview | null>(null);
  const [lookupId, setLookupId] = useState("EMP-0006");
  const [identity360, setIdentity360] = useState<Record<string, unknown> | null>(null);
  const [reportStatus, setReportStatus] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  async function refresh() {
    try {
      const data = await fetch(`${BASE}/api/master/overview`).then((r) => r.json());
      setOverview(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
    }
  }

  useEffect(() => {
    void refresh();
  }, []);

  async function inspectIdentity(e: React.FormEvent) {
    e.preventDefault();
    const res = await fetch(`${BASE}/api/identities/${lookupId}`);
    if (res.ok) setIdentity360(await res.json());
    else setIdentity360({ error: `HTTP ${res.status}` });
  }

  async function generateReports() {
    const res = await fetch(`${BASE}/api/reports/generate-all`, { method: "POST" });
    const data = await res.json();
    setReportStatus(`Generated ${data.generated_count} compliance reports into ${data.output_dir}`);
  }

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100 p-6">
      <div className="max-w-7xl mx-auto space-y-6">
        <header className="flex flex-wrap items-center justify-between gap-4 border-b border-slate-800 pb-4">
          <div>
            <div className="text-xs uppercase tracking-wider text-emerald-400 font-semibold">Nexora Technologies · Enterprise Identity Security</div>
            <h1 className="text-2xl font-bold text-white flex items-center gap-2">
              <Shield className="w-6 h-6 text-emerald-400" /> IdentityForge Master Console
            </h1>
          </div>
          <div className="flex flex-wrap gap-2 text-xs">
            <a href="http://localhost:3001" target="_blank" rel="noreferrer" className="px-3 py-1.5 rounded-lg bg-indigo-700 hover:bg-indigo-600 inline-flex items-center gap-1">
              Identity360 <ExternalLink className="w-3 h-3" />
            </a>
            <a href="http://localhost:3002" target="_blank" rel="noreferrer" className="px-3 py-1.5 rounded-lg bg-sky-700 hover:bg-sky-600 inline-flex items-center gap-1">
              ZeroTrust IAM <ExternalLink className="w-3 h-3" />
            </a>
            <a href="http://localhost:3003" target="_blank" rel="noreferrer" className="px-3 py-1.5 rounded-lg bg-amber-700 hover:bg-amber-600 inline-flex items-center gap-1">
              PrivilegeGuard <ExternalLink className="w-3 h-3" />
            </a>
            <button onClick={() => void generateReports()} className="px-3 py-1.5 rounded-lg bg-emerald-700 hover:bg-emerald-600 inline-flex items-center gap-1">
              <FileCheck2 className="w-3.5 h-3.5" /> Export 9 Compliance Reports
            </button>
          </div>
        </header>

        {error && <div className="rounded-lg border border-rose-500/40 bg-rose-950/60 px-4 py-2 text-xs text-rose-200">{error}</div>}
        {reportStatus && <div className="rounded-lg border border-emerald-500/40 bg-emerald-950/60 px-4 py-2 text-xs text-emerald-200">{reportStatus}</div>}

        <div className="grid grid-cols-2 lg:grid-cols-6 gap-4">
          {[
            { label: "Total Identities", value: overview?.total_identities ?? 0, icon: Users },
            { label: "Connected Systems", value: overview?.connected_systems ?? 0, icon: Activity },
            { label: "Pending Requests", value: overview?.pending_requests ?? 0, icon: Shield },
            { label: "Privileged Accounts", value: overview?.privileged_accounts ?? 0, icon: Lock },
            { label: "MFA Coverage", value: `${overview?.mfa_coverage_pct ?? 0}%`, icon: CheckCircle2 },
            { label: "Security Findings", value: overview?.security_findings ?? 0, icon: ShieldAlert },
          ].map((c) => {
            const Icon = c.icon;
            return (
              <div key={c.label} className="rounded-xl border border-slate-800 bg-slate-900 p-4">
                <div className="text-xs text-slate-400 flex items-center gap-1"><Icon className="w-3.5 h-3.5" /> {c.label}</div>
                <div className="text-2xl font-bold mt-1">{c.value}</div>
              </div>
            );
          })}
        </div>

        <div className="grid lg:grid-cols-3 gap-6">
          {[
            { key: "identity360", title: "Identity360", sub: "midPoint · Samba AD · GLPI" },
            { key: "zerotrust_iam", title: "ZeroTrust IAM", sub: "Keycloak · OPA · Federation" },
            { key: "privilegeguard", title: "PrivilegeGuard", sub: "JumpServer · OpenBao · Wazuh" },
          ].map((p) => {
            const data = overview?.platform_health?.[p.key];
            return (
              <div key={p.key} className="rounded-xl border border-slate-800 bg-slate-900 p-4 space-y-2">
                <div className="flex justify-between items-center">
                  <div>
                    <div className="font-semibold text-white">{p.title}</div>
                    <div className="text-xs text-slate-400">{p.sub}</div>
                  </div>
                  <span className={`text-xs uppercase px-2 py-0.5 rounded ${data?.status === "healthy" ? "bg-emerald-950 text-emerald-300" : "bg-amber-950 text-amber-300"}`}>
                    {data?.status ?? "offline"}
                  </span>
                </div>
                <div className="space-y-1 pt-2 border-t border-slate-800">
                  {Object.entries(data?.dependencies ?? {}).map(([dep, info]) => (
                    <div key={dep} className="flex justify-between text-xs">
                      <span className="text-slate-400">{dep}</span>
                      <span className={info.healthy ? "text-emerald-400" : "text-amber-400"}>{info.healthy ? "Healthy" : "Degraded"}</span>
                    </div>
                  ))}
                </div>
              </div>
            );
          })}
        </div>

        <div className="grid lg:grid-cols-2 gap-6">
          <div className="rounded-xl border border-slate-800 bg-slate-900 p-4 space-y-3">
            <h2 className="text-sm font-semibold">Unified Employee 360° Inspector</h2>
            <form onSubmit={(e) => void inspectIdentity(e)} className="flex gap-2">
              <input value={lookupId} onChange={(e) => setLookupId(e.target.value)} className="flex-1 rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm font-mono" />
              <button type="submit" className="px-3 py-2 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-sm inline-flex items-center gap-1">
                <Search className="w-4 h-4" /> Inspect
              </button>
            </form>
            {identity360 && (
              <pre className="rounded-lg bg-slate-950 p-3 text-xs font-mono text-emerald-300 overflow-auto max-h-72">
                {JSON.stringify(identity360, null, 2)}
              </pre>
            )}
          </div>

          <div className="rounded-xl border border-slate-800 bg-slate-900 p-4 space-y-2">
            <h2 className="text-sm font-semibold">Cross-Platform Identity Lifecycle Activity</h2>
            {overview?.lifecycle_activity.length ? (
              overview.lifecycle_activity.map((ev) => (
                <div key={ev.event_id} className="flex justify-between text-xs bg-slate-950/70 rounded px-3 py-2">
                  <span><b className="font-mono">{ev.employee_id}</b> · {ev.event_type.toUpperCase()}</span>
                  <span className="text-slate-400">{ev.status} · {ev.created_at.slice(0, 19)}</span>
                </div>
              ))
            ) : (
              <div className="text-xs text-slate-400">No lifecycle events recorded yet. Trigger Joiner/Mover/Leaver in Identity360.</div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
