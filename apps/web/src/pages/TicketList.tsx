import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { createTicket, listTickets } from "../api";

type Ticket = {
  id: string;
  raw_message: string;
  channel: string | null;
  status: string;
  created_at: string | null;
};

export default function TicketList() {
  const [tickets, setTickets] = useState<Ticket[]>([]);
  const [message, setMessage] = useState("");
  const [channel, setChannel] = useState("Email");
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  async function refresh() {
    setError(null);
    const { data } = await listTickets();
    setTickets(data);
  }

  useEffect(() => {
    refresh().catch((e) => setError(String(e)));
  }, []);

  async function onCreate(e: React.FormEvent) {
    e.preventDefault();
    setLoading(true);
    setError(null);
    try {
      await createTicket(message, channel || undefined);
      setMessage("");
      await refresh();
    } catch (err) {
      setError(String(err));
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-2xl font-semibold text-white">Tickets</h1>
        <p className="mt-1 text-sm text-slate-400">Create a ticket, then open it to run triage.</p>
      </div>

      <form
        onSubmit={onCreate}
        className="space-y-3 rounded-xl border border-slate-800 bg-slate-900/50 p-4"
      >
        <div className="grid gap-3 md:grid-cols-3">
          <label className="md:col-span-2">
            <span className="text-xs font-medium text-slate-400">Message</span>
            <textarea
              value={message}
              onChange={(e) => setMessage(e.target.value)}
              className="mt-1 w-full rounded-lg border border-slate-800 bg-slate-950 px-3 py-2 text-sm text-slate-100"
              rows={4}
              required
            />
          </label>
          <label>
            <span className="text-xs font-medium text-slate-400">Channel</span>
            <input
              value={channel}
              onChange={(e) => setChannel(e.target.value)}
              className="mt-1 w-full rounded-lg border border-slate-800 bg-slate-950 px-3 py-2 text-sm text-slate-100"
            />
          </label>
        </div>
        <button
          type="submit"
          disabled={loading}
          className="rounded-lg bg-indigo-500 px-4 py-2 text-sm font-medium text-white hover:bg-indigo-400 disabled:opacity-50"
        >
          {loading ? "Saving…" : "Create ticket"}
        </button>
        {error && <p className="text-sm text-rose-400">{error}</p>}
      </form>

      <div className="overflow-hidden rounded-xl border border-slate-800">
        <table className="w-full text-left text-sm">
          <thead className="bg-slate-900 text-xs uppercase text-slate-400">
            <tr>
              <th className="px-4 py-3">Status</th>
              <th className="px-4 py-3">Channel</th>
              <th className="px-4 py-3">Preview</th>
              <th className="px-4 py-3" />
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-800 bg-slate-950/40">
            {tickets.map((t) => (
              <tr key={t.id} className="hover:bg-slate-900/60">
                <td className="px-4 py-3 text-slate-200">{t.status}</td>
                <td className="px-4 py-3 text-slate-300">{t.channel ?? "—"}</td>
                <td className="max-w-md truncate px-4 py-3 text-slate-300">{t.raw_message}</td>
                <td className="px-4 py-3 text-right">
                  <Link
                    to={`/tickets/${t.id}`}
                    className="text-indigo-400 hover:text-indigo-300"
                  >
                    Open
                  </Link>
                </td>
              </tr>
            ))}
            {tickets.length === 0 && (
              <tr>
                <td colSpan={4} className="px-4 py-8 text-center text-slate-500">
                  No tickets yet.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
