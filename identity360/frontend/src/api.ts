const BASE = import.meta.env.VITE_API_BASE ?? "";

let cachedToken: string | null = null;

export async function ensureToken(): Promise<string> {
  if (cachedToken) return cachedToken;
  const resp = await fetch(`${BASE}/api/auth/dev-token?username=iga-console&role=iga-admin`, {
    method: "POST",
  });
  if (!resp.ok) throw new Error(`Auth failed: HTTP ${resp.status}`);
  const data = (await resp.json()) as { access_token: string };
  cachedToken = data.access_token;
  return cachedToken;
}

export async function apiFetch<T>(path: string, init?: RequestInit): Promise<T> {
  const token = await ensureToken();
  const res = await fetch(`${BASE}${path}`, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${token}`,
      ...(init?.headers ?? {}),
    },
  });
  if (!res.ok) {
    const errText = await res.text();
    throw new Error(errText || `HTTP ${res.status}`);
  }
  return (await res.json()) as T;
}
