import { useEffect, useState } from "react";
import {
  Activity,
  ExternalLink,
  Fingerprint,
  KeyRound,
  Lock,
  LogOut,
  ShieldCheck,
  Users,
} from "lucide-react";

interface AppItem {
  id: string;
  name: string;
  subtitle: string;
  protocol: string;
  url: string;
}

interface PortalMe {
  username: string;
  full_name: string;
  department: string;
  mfa_enabled: boolean;
  mfa_verified_session: boolean;
  corporate_identity_verified: boolean;
  active_sessions: number;
  passkey_registered: boolean;
  roles: string[];
}

interface OidcConfig {
  authorization_endpoint: string;
  token_endpoint: string;
  end_session_endpoint: string;
  account_mfa_console: string;
  client_id: string;
}

interface AdminOverview {
  keycloak_connected?: boolean;
  total_users: number;
  mfa_enrolled: number;
  mfa_coverage_pct: number;
  active_sessions: { session_id: string; username: string; client_id: string; auth_method: string; mfa_verified: boolean }[];
  recent_events: { event_id: string; username: string; event_type: string; protocol: string; outcome: string; detail: string; occurred_at: string }[];
}

const BASE = import.meta.env.VITE_API_BASE ?? "";

function base64Url(buf: ArrayBuffer): string {
  const bytes = new Uint8Array(buf);
  let str = "";
  bytes.forEach((b) => {
    str += String.fromCharCode(b);
  });
  return btoa(str).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
}

async function generatePkce(): Promise<{ verifier: string; challenge: string }> {
  const raw = crypto.getRandomValues(new Uint8Array(32));
  const verifier = base64Url(raw.buffer);
  const digest = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(verifier));
  return { verifier, challenge: base64Url(digest) };
}

export function App() {
  const [view, setView] = useState<"portal" | "admin">("portal");
  const [oidcCfg, setOidcCfg] = useState<OidcConfig | null>(null);
  const [token, setToken] = useState<string | null>(() => sessionStorage.getItem("if_zt_access_token"));
  const [me, setMe] = useState<PortalMe | null>(null);
  const [apps, setApps] = useState<AppItem[]>([]);
  const [admin, setAdmin] = useState<AdminOverview | null>(null);
  const [health, setHealth] = useState<Record<string, { healthy: boolean; detail: string }>>({});
  const [ledgerResult, setLedgerResult] = useState<string | null>(null);
  const [statusMsg, setStatusMsg] = useState<string | null>(null);

  async function loadPublic() {
    const [aRes, admRes, hRes, cfgRes] = await Promise.all([
      fetch(`${BASE}/api/applications`).then((r) => r.json()),
      fetch(`${BASE}/api/admin/overview`).then((r) => r.json()),
      fetch(`${BASE}/api/health`).then((r) => r.json()),
      fetch(`${BASE}/api/auth/oidc-config`).then((r) => r.json()),
    ]);
    setApps(aRes.applications ?? []);
    setAdmin(admRes);
    setHealth(hRes.dependencies ?? {});
    setOidcCfg(cfgRes);
    return cfgRes as OidcConfig;
  }

  async function loadMe(tok: string) {
    const res = await fetch(`${BASE}/api/portal/me`, {
      headers: { Authorization: `Bearer ${tok}` },
    });
    if (res.ok) {
      setMe(await res.json());
    } else {
      sessionStorage.removeItem("if_zt_access_token");
      setToken(null);
      setMe(null);
    }
  }

  useEffect(() => {
    void (async () => {
      const cfg = await loadPublic();
      const params = new URLSearchParams(window.location.search);
      const code = params.get("code");
      const verifier = sessionStorage.getItem("if_pkce_verifier");
      if (code && verifier && cfg?.token_endpoint) {
        sessionStorage.removeItem("if_pkce_verifier");
        const body = new URLSearchParams({
          grant_type: "authorization_code",
          client_id: cfg.client_id,
          code,
          redirect_uri: `${window.location.origin}/`,
          code_verifier: verifier,
        });
        const tokRes = await fetch(cfg.token_endpoint, {
          method: "POST",
          headers: { "Content-Type": "application/x-www-form-urlencoded" },
          body: body.toString(),
        });
        const tokData = await tokRes.json();
        window.history.replaceState({}, document.title, "/");
        if (tokRes.ok && tokData.access_token) {
          sessionStorage.setItem("if_zt_access_token", tokData.access_token);
          if (tokData.id_token) sessionStorage.setItem("if_zt_id_token", tokData.id_token);
          setToken(tokData.access_token);
          await loadMe(tokData.access_token);
          await loadPublic();
          setStatusMsg("Authenticated authoritatively via Keycloak OIDC + PKCE (S256).");
        } else {
          setStatusMsg(`Keycloak PKCE token exchange failed: ${tokData.error_description ?? tokData.error}`);
        }
      } else if (token) {
        await loadMe(token);
      }
    })();
  }, []);

  async function startKeycloakLogin() {
    const cfg = oidcCfg ?? (await loadPublic());
    const { verifier, challenge } = await generatePkce();
    sessionStorage.setItem("if_pkce_verifier", verifier);
    const url = new URL(cfg.authorization_endpoint);
    url.searchParams.set("client_id", cfg.client_id);
    url.searchParams.set("response_type", "code");
    url.searchParams.set("scope", "openid profile email");
    url.searchParams.set("redirect_uri", `${window.location.origin}/`);
    url.searchParams.set("code_challenge", challenge);
    url.searchParams.set("code_challenge_method", "S256");
    window.location.href = url.toString();
  }

  async function testProtectedApi() {
    if (!token) return;
    const res = await fetch(`${BASE}/api/protected/finance/ledger`, {
      headers: { Authorization: `Bearer ${token}` },
    });
    const txt = await res.text();
    setLedgerResult(`HTTP ${res.status}: ${txt}`);
  }

  async function handleLogout() {
    if (token) {
      await fetch(`${BASE}/api/auth/logout`, {
        method: "POST",
        headers: { Authorization: `Bearer ${token}` },
      });
    }
    const idTok = sessionStorage.getItem("if_zt_id_token");
    sessionStorage.removeItem("if_zt_access_token");
    sessionStorage.removeItem("if_zt_id_token");
    setToken(null);
    setMe(null);
    setStatusMsg("Single Logout (SLO) triggered; Keycloak & ZeroTrust sessions revoked.");
    if (oidcCfg?.end_session_endpoint && idTok) {
      const url = new URL(oidcCfg.end_session_endpoint);
      url.searchParams.set("id_token_hint", idTok);
      url.searchParams.set("post_logout_redirect_uri", `${window.location.origin}/`);
      window.location.href = url.toString();
      return;
    }
    await loadPublic();
  }

  async function revokeUserSessions(targetUser: string) {
    if (!token) {
      setStatusMsg("Sign in as arjun.mehta (it-sysadmin) via Keycloak to revoke user sessions.");
      return;
    }
    const res = await fetch(`${BASE}/api/sessions/revoke-user/${targetUser}`, {
      method: "POST",
      headers: { Authorization: `Bearer ${token}` },
    });
    const data = await res.json();
    setStatusMsg(res.ok ? `Revoked sessions for ${targetUser} in Keycloak & ZeroTrust` : data.detail);
    await loadPublic();
  }

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100 p-6">
      <div className="max-w-6xl mx-auto space-y-6">
        <header className="flex flex-wrap items-center justify-between gap-4 border-b border-slate-800 pb-4">
          <div>
            <div className="text-xs uppercase tracking-wider text-sky-400 font-semibold">Nexora Technologies · ZeroTrust IAM</div>
            <h1 className="text-2xl font-bold text-white">Enterprise Access Portal &amp; Federation</h1>
          </div>
          <div className="flex items-center gap-2">
            <button onClick={() => setView("portal")} className={`px-3 py-1.5 rounded-lg text-sm font-medium ${view === "portal" ? "bg-sky-600 text-white" : "bg-slate-800"}`}>
              Employee Portal
            </button>
            <button onClick={() => setView("admin")} className={`px-3 py-1.5 rounded-lg text-sm font-medium ${view === "admin" ? "bg-sky-600 text-white" : "bg-slate-800"}`}>
              Operational Console
            </button>
            <a href="http://localhost:8081/admin" target="_blank" rel="noreferrer" className="px-3 py-1.5 rounded-lg border border-slate-700 text-xs inline-flex items-center gap-1 hover:bg-slate-800">
              Keycloak Admin <ExternalLink className="w-3.5 h-3.5" />
            </a>
          </div>
        </header>

        {statusMsg && (
          <div className="rounded-lg border border-sky-500/40 bg-sky-950/60 px-4 py-2.5 text-sm text-sky-200">
            {statusMsg}
          </div>
        )}

        {view === "portal" && (
          <div className="grid lg:grid-cols-3 gap-6">
            <div className="lg:col-span-2 space-y-6">
              {!me ? (
                <div className="rounded-xl border border-slate-800 bg-slate-900 p-6 space-y-4">
                  <div className="flex items-center gap-2 text-lg font-semibold">
                    <Lock className="w-5 h-5 text-sky-400" /> Authoritative Keycloak Corporate SSO
                  </div>
                  <p className="text-sm text-slate-300">
                    Authentication, MFA (FreeOTP TOTP), WebAuthn passkeys, and Samba AD federation execute natively through Keycloak 26.8 using Authorization Code + PKCE (S256).
                  </p>
                  <div className="flex flex-wrap gap-3">
                    <button type="button" onClick={() => void startKeycloakLogin()} className="px-4 py-2 rounded-lg bg-sky-600 hover:bg-sky-500 text-sm font-medium">
                      Sign In with Keycloak SSO (OIDC + PKCE)
                    </button>
                    {oidcCfg?.account_mfa_console && (
                      <a href={oidcCfg.account_mfa_console} target="_blank" rel="noreferrer" className="px-3 py-2 rounded-lg bg-slate-800 hover:bg-slate-700 text-xs inline-flex items-center gap-1.5">
                        Manage FreeOTP TOTP &amp; Passkeys <ExternalLink className="w-3.5 h-3.5" />
                      </a>
                    )}
                  </div>
                </div>
              ) : (
                <div className="rounded-xl border border-slate-800 bg-slate-900 p-6 flex flex-wrap justify-between items-center gap-4">
                  <div>
                    <h2 className="text-xl font-bold text-white">Welcome, {me.full_name}</h2>
                    <p className="text-sm text-sky-300">
                      {me.department} department · {me.mfa_verified_session ? "MFA verified" : "Keycloak OIDC session"}
                    </p>
                    <div className="text-xs text-slate-400 mt-1 font-mono">Roles: {me.roles.join(", ")}</div>
                  </div>
                  <button onClick={() => void handleLogout()} className="px-3 py-2 rounded-lg bg-rose-700 hover:bg-rose-600 text-xs font-medium inline-flex items-center gap-1.5">
                    <LogOut className="w-3.5 h-3.5" /> Single Logout
                  </button>
                </div>
              )}

              <div>
                <h3 className="text-sm font-semibold text-slate-300 mb-3">Approved Enterprise Applications</h3>
                <div className="grid sm:grid-cols-2 gap-4">
                  {apps.map((app) => (
                    <div key={app.id} className="rounded-xl border border-slate-800 bg-slate-900 p-4 flex flex-col justify-between gap-3">
                      <div>
                        <div className="flex justify-between items-center">
                          <span className="font-semibold text-white">{app.name}</span>
                          <span className="text-[11px] font-mono px-2 py-0.5 rounded bg-slate-800 text-sky-300">{app.protocol}</span>
                        </div>
                        <p className="text-xs text-slate-400 mt-1">{app.subtitle}</p>
                      </div>
                      {app.id === "finance-portal" ? (
                        <button onClick={() => void testProtectedApi()} className="text-xs text-left text-sky-400 hover:underline">
                          Verify OAuth2 + OPA ABAC Call →
                        </button>
                      ) : (
                        <a href={app.url} target="_blank" rel="noreferrer" className="text-xs text-sky-400 hover:underline inline-flex items-center gap-1">
                          Open Application <ExternalLink className="w-3 h-3" />
                        </a>
                      )}
                    </div>
                  ))}
                </div>
                {ledgerResult && (
                  <pre className="mt-3 rounded-lg border border-slate-800 bg-slate-900 p-3 text-xs font-mono text-emerald-300 overflow-x-auto">
                    {ledgerResult}
                  </pre>
                )}
              </div>
            </div>

            <div className="rounded-xl border border-slate-800 bg-slate-900 p-5 space-y-4 h-fit">
              <div className="flex items-center gap-2 font-semibold text-white">
                <ShieldCheck className="w-5 h-5 text-emerald-400" /> My Identity Security
              </div>
              <div className="space-y-3 text-sm">
                <div className="flex justify-between">
                  <span className="text-slate-400">Multi-factor authentication</span>
                  <span className={me?.mfa_verified_session ? "text-emerald-400" : "text-amber-400"}>{me?.mfa_verified_session ? "Verified" : "Keycloak Policy"}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-slate-400">Corporate identity</span>
                  <span className="text-emerald-400">{me ? "Keycloak Verified" : "Sign in required"}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-slate-400">Active sessions</span>
                  <span className="font-mono">{me?.active_sessions ?? 0}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-slate-400">Passwordless login</span>
                  <span className={me?.passkey_registered ? "text-emerald-400" : "text-slate-400"}>
                    {me?.passkey_registered ? "Registered" : "Keycloak WebAuthn"}
                  </span>
                </div>
              </div>
            </div>
          </div>
        )}

        {view === "admin" && (
          <div className="space-y-6">
            <div className="grid sm:grid-cols-4 gap-4">
              <div className="rounded-xl border border-slate-800 bg-slate-900 p-4">
                <div className="text-xs text-slate-400 flex items-center gap-1"><Users className="w-3.5 h-3.5" /> Keycloak / Synced Users</div>
                <div className="text-2xl font-bold mt-1">{admin?.total_users ?? 0}</div>
              </div>
              <div className="rounded-xl border border-slate-800 bg-slate-900 p-4">
                <div className="text-xs text-slate-400 flex items-center gap-1"><Fingerprint className="w-3.5 h-3.5" /> MFA Coverage</div>
                <div className="text-2xl font-bold mt-1">{admin?.mfa_coverage_pct ?? 0}%</div>
              </div>
              <div className="rounded-xl border border-slate-800 bg-slate-900 p-4">
                <div className="text-xs text-slate-400 flex items-center gap-1"><KeyRound className="w-3.5 h-3.5" /> Tracked Revocable Sessions</div>
                <div className="text-2xl font-bold mt-1">{admin?.active_sessions.length ?? 0}</div>
              </div>
              <div className="rounded-xl border border-slate-800 bg-slate-900 p-4">
                <div className="text-xs text-slate-400 flex items-center gap-1"><Activity className="w-3.5 h-3.5" /> Auth &amp; SCIM Events</div>
                <div className="text-2xl font-bold mt-1">{admin?.recent_events.length ?? 0}</div>
              </div>
            </div>

            <div className="grid md:grid-cols-2 gap-4">
              <div className="rounded-xl border border-slate-800 bg-slate-900 p-4 space-y-2">
                <h2 className="text-sm font-semibold">Federation &amp; Policy Health</h2>
                {Object.entries(health).map(([k, v]) => (
                  <div key={k} className="flex justify-between text-xs bg-slate-950/70 rounded px-3 py-2">
                    <span className="uppercase">{k}</span>
                    <span className={v.healthy ? "text-emerald-400" : "text-amber-400"}>{v.detail}</span>
                  </div>
                ))}
              </div>
              <div className="rounded-xl border border-slate-800 bg-slate-900 p-4 space-y-2">
                <h2 className="text-sm font-semibold">Session Revocation Controls</h2>
                <div className="flex justify-between items-center text-xs bg-slate-950/70 rounded px-3 py-2">
                  <span>rahul.sharma · nexora-portal (Keycloak OIDC)</span>
                  <button onClick={() => void revokeUserSessions("rahul.sharma")} className="text-rose-400 hover:underline">Revoke in Keycloak</button>
                </div>
                {admin?.active_sessions.map((s) => (
                  <div key={s.session_id} className="flex justify-between items-center text-xs bg-slate-950/70 rounded px-3 py-2">
                    <span>{s.username} · {s.client_id} ({s.auth_method})</span>
                    <button onClick={() => void revokeUserSessions(s.username)} className="text-rose-400 hover:underline">Revoke</button>
                  </div>
                ))}
              </div>
            </div>

            <div className="rounded-xl border border-slate-800 bg-slate-900 overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead className="border-b border-slate-800 text-slate-400 uppercase">
                  <tr>
                    <th className="p-3">Time</th>
                    <th className="p-3">Username</th>
                    <th className="p-3">Event</th>
                    <th className="p-3">Protocol</th>
                    <th className="p-3">Outcome</th>
                    <th className="p-3">Detail</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800">
                  {admin?.recent_events.map((ev) => (
                    <tr key={ev.event_id}>
                      <td className="p-3 font-mono">{ev.occurred_at.slice(0, 19)}</td>
                      <td className="p-3">{ev.username}</td>
                      <td className="p-3 font-mono text-sky-300">{ev.event_type}</td>
                      <td className="p-3">{ev.protocol}</td>
                      <td className="p-3">{ev.outcome}</td>
                      <td className="p-3 text-slate-400">{ev.detail}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
