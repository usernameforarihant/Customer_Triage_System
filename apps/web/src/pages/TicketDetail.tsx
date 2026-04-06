import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { getTicket, runTriage, submitFeedback } from "../api";

export default function TicketDetail() {
  const { id } = useParams<{ id: string }>();
  const [data, setData] = useState<any>(null);
  const [triage, setTriage] = useState<any>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [fbNotes, setFbNotes] = useState("");
  const [fbRating, setFbRating] = useState("ok");

  async function load() {
    if (!id) return;
    setError(null);
    const { data: d } = await getTicket(id);
    setData(d);
  }

  useEffect(() => {
    load().catch((e) => setError(String(e)));
  }, [id]);

  async function onTriage() {
    if (!id) return;
    setLoading(true);
    setError(null);
    try {
      const { data: tr } = await runTriage(id);
      setTriage(tr);
      await load();
    } catch (e) {
      setError(String(e));
    } finally {
      setLoading(false);
    }
  }

  async function onFeedback() {
    if (!id) return;
    setError(null);
    try {
      await submitFeedback({
        ticket_id: id,
        triage_result_id: data?.latest_triage?.id,
        rating: fbRating,
        notes: fbNotes || null,
        corrections: null,
      });
      setFbNotes("");
      await load();
    } catch (e) {
      setError(String(e));
    }
  }

  if (!id) return null;
  const ticket = data?.ticket;
  const latest = data?.latest_triage;

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between gap-4">
        <div>
          <Link to="/" className="text-sm text-indigo-400 hover:text-indigo-300">
            &larr; Back
          </Link>
          <h1 className="mt-2 text-2xl font-semibold text-white">Ticket</h1>
          <p className="text-xs text-slate-500">{id}</p>
        </div>
        <button
          type="button"
          onClick={onTriage}
          disabled={loading}
          className="rounded-lg bg-indigo-500 px-4 py-2 text-sm font-medium text-white hover:bg-indigo-400 disabled:opacity-50"
        >
          {loading ? "Running…" : "Run triage"}
        </button>
      </div>

      {error && <p className="rounded-lg border border-rose-900 bg-rose-950/40 p-3 text-sm text-rose-200">{error}</p>}

      {ticket && (
        <section className="rounded-xl border border-slate-800 bg-slate-900/50 p-4">
          <h2 className="text-sm font-medium text-slate-400">Raw message</h2>
          <p className="mt-2 whitespace-pre-wrap text-slate-100">{ticket.raw_message}</p>
          <div className="mt-3 flex gap-4 text-xs text-slate-500">
            <span>Status: {ticket.status}</span>
            <span>Channel: {ticket.channel ?? "—"}</span>
          </div>
        </section>
      )}

      {(triage || latest) && (
        <section className="rounded-xl border border-slate-800 bg-slate-900/50 p-4">
          <h2 className="text-sm font-medium text-slate-400">Triage output</h2>
          <div className="mt-3 grid gap-3 md:grid-cols-2">
            <div className="rounded-lg bg-slate-950/60 p-3 text-sm">
              <div>
                <span className="text-slate-500">Category:</span>{" "}
                <span className="text-slate-100">{(triage || latest).category}</span>
              </div>
              <div>
                <span className="text-slate-500">Priority:</span>{" "}
                <span className="text-slate-100">{(triage || latest).priority}</span>
              </div>
              <div>
                <span className="text-slate-500">Team:</span>{" "}
                <span className="text-slate-100">{(triage || latest).team}</span>
              </div>
            </div>
            <div className="rounded-lg bg-slate-950/60 p-3 text-sm text-slate-200">
              <div className="text-xs text-slate-500">Entities</div>
              <pre className="mt-1 overflow-x-auto text-xs">
                {JSON.stringify((triage || latest).entities ?? {}, null, 2)}
              </pre>
            </div>
          </div>
          <div className="mt-4">
            <div className="text-xs text-slate-500">Draft reply</div>
            <p className="mt-1 whitespace-pre-wrap text-slate-100">
              {(triage || latest).draft_reply}
            </p>
          </div>
          {Array.isArray((triage || latest).chunks) && (triage || latest).chunks.length > 0 && (
            <details className="mt-4 text-sm">
              <summary className="cursor-pointer text-indigo-300">Retrieved chunks</summary>
              <ul className="mt-2 space-y-2 text-slate-300">
                {(triage || latest).chunks.map((c: any) => (
                  <li key={c.id} className="rounded border border-slate-800 p-2 text-xs">
                    <div className="font-mono text-slate-500">{c.id}</div>
                    <div className="mt-1 line-clamp-4">{c.text}</div>
                  </li>
                ))}
              </ul>
            </details>
          )}
          <div className="mt-3 text-xs text-slate-500">
            trace={(triage || latest).trace_id} run={(triage || latest).run_id}
          </div>
        </section>
      )}

      <section className="rounded-xl border border-slate-800 bg-slate-900/50 p-4">
        <h2 className="text-sm font-medium text-slate-400">Feedback</h2>
        <div className="mt-3 flex flex-col gap-3 md:flex-row">
          <select
            value={fbRating}
            onChange={(e) => setFbRating(e.target.value)}
            className="rounded-lg border border-slate-800 bg-slate-950 px-3 py-2 text-sm text-slate-100"
          >
            <option value="good">good</option>
            <option value="ok">ok</option>
            <option value="bad">bad</option>
          </select>
          <input
            value={fbNotes}
            onChange={(e) => setFbNotes(e.target.value)}
            placeholder="Notes"
            className="flex-1 rounded-lg border border-slate-800 bg-slate-950 px-3 py-2 text-sm text-slate-100"
          />
          <button
            type="button"
            onClick={onFeedback}
            className="rounded-lg border border-slate-700 px-4 py-2 text-sm text-slate-100 hover:bg-slate-800"
          >
            Submit
          </button>
        </div>
      </section>

      {Array.isArray(data?.events) && data.events.length > 0 && (
        <section className="rounded-xl border border-slate-800 bg-slate-900/50 p-4">
          <h2 className="text-sm font-medium text-slate-400">Event timeline</h2>
          <ul className="mt-3 space-y-2 text-xs text-slate-400">
            {data.events.map((ev: any) => (
              <li key={ev.id}>
                <span className="text-slate-500">{ev.created_at}</span> — {ev.event_type}
              </li>
            ))}
          </ul>
        </section>
      )}
    </div>
  );
}
