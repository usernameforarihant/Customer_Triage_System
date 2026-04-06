const API_KEY = import.meta.env.VITE_API_KEY ?? "dev-key-change-me";
const API_BASE = import.meta.env.VITE_API_BASE ?? "";

async function apiFetch(path: string, init: RequestInit = {}) {
  const headers = new Headers(init.headers);
  headers.set("X-API-Key", API_KEY);
  if (!headers.has("Content-Type") && init.body && typeof init.body === "string") {
    headers.set("Content-Type", "application/json");
  }
  const url = `${API_BASE}${path}`;
  const res = await fetch(url, { ...init, headers });
  const trace = res.headers.get("X-Trace-Id");
  if (!res.ok) {
    const text = await res.text();
    throw new Error(`${res.status} ${text} trace=${trace}`);
  }
  return { data: await res.json(), trace };
}

export async function listTickets() {
  return apiFetch("/v1/tickets");
}

export async function createTicket(message: string, channel?: string) {
  return apiFetch("/v1/tickets", {
    method: "POST",
    body: JSON.stringify({ message, channel }),
  });
}

export async function getTicket(id: string) {
  return apiFetch(`/v1/tickets/${id}`);
}

export async function runTriage(id: string) {
  return apiFetch(`/v1/tickets/${id}/triage`, { method: "POST" });
}

export async function submitFeedback(payload: {
  ticket_id: string;
  triage_result_id?: string | null;
  corrections?: Record<string, unknown> | null;
  rating?: string | null;
  notes?: string | null;
}) {
  return apiFetch("/v1/feedback", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}
