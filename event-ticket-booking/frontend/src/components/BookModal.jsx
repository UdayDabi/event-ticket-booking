import { useState } from "react";
import { api } from "../api";
import { themeOf } from "../theme";
import { formatDate, money } from "../utils";

export default function BookModal({ event, onClose, onBooked }) {
  const [tickets, setTickets] = useState(1);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const t = themeOf(event.category);

  const change = (delta) =>
    setTickets((n) => Math.min(event.seats_available, Math.max(1, n + delta)));

  async function submit(e) {
    e.preventDefault();
    setError("");
    setBusy(true);
    try {
      await api(`/api/events/${event.id}/book`, { method: "POST", body: { tickets } });
      onBooked(`🎉 Booked ${tickets} ticket(s) for ${event.name}!`);
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 p-4 backdrop-blur-sm">
      <form onSubmit={submit} className="animate-fade-up w-full max-w-sm overflow-hidden rounded-3xl border border-white/10 bg-[#13131f] shadow-2xl">
        <div className={`bg-gradient-to-br ${t.grad} p-6`}>
          <div className="text-4xl">{t.emoji}</div>
          <h2 className="mt-2 font-display text-xl font-extrabold text-white">{event.name}</h2>
          <p className="text-sm text-white/80">{formatDate(event.date_time)}</p>
        </div>

        <div className="p-6">
          <label className="label">Number of tickets</label>
          <div className="flex items-center justify-between rounded-2xl border border-white/10 bg-white/5 p-2">
            <button type="button" className="btn btn-ghost h-10 w-10 text-lg" onClick={() => change(-1)}>−</button>
            <span className="font-display text-3xl font-extrabold">{tickets}</span>
            <button type="button" className="btn btn-ghost h-10 w-10 text-lg" onClick={() => change(1)}>+</button>
          </div>
          <p className="mt-2 text-center text-xs text-slate-500">{event.seats_available} seats available</p>

          <div className="mt-5 flex items-center justify-between rounded-2xl bg-white/5 px-4 py-3">
            <span className="text-sm text-slate-400">{tickets} × {money(event.ticket_price)}</span>
            <span className="font-display text-xl font-extrabold text-gradient">{money(event.ticket_price * tickets)}</span>
          </div>

          {error && <p className="mt-3 rounded-xl bg-rose-50 px-3 py-2 text-sm text-rose-700">{error}</p>}

          <div className="mt-5 flex justify-end gap-2">
            <button type="button" className="btn btn-ghost" onClick={onClose}>Cancel</button>
            <button className="btn btn-primary px-6" disabled={busy}>{busy ? "Booking..." : "Confirm booking"}</button>
          </div>
        </div>
      </form>
    </div>
  );
}