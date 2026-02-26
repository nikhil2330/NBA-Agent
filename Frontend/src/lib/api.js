const API_BASE = import.meta.env.VITE_API_BASE || "http://localhost:8000";

export function healthUrl() {
  return `${API_BASE}/health`;
}

export async function postChat({ message, history }) {
  const r = await fetch(`${API_BASE}/chat`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ message, history }),
  });

  if (!r.ok) {
    const text = await r.text().catch(() => "");
    throw new Error(text || `Request failed: ${r.status}`);
  }
  return r.json();
}