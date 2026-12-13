import { useState } from "react";
import { api } from "../api";
import { CATEGORIES, fromLocalInput, toLocalInput } from "../utils";

export default function EventFormModal({ event, onClose, onSaved }) {
  const editing = Boolean(event);
  const [form, setForm] = useState({
    event_code: event?.event_code ?? "",
    name: event?.name ?? "",
    venue: event?.venue ?? "",
    category: event?.category ?? "concert",
    date_time: event ? toLocalInput(event.date_time) : "",
    ticket_price: event?.ticket_price ?? "",
    seats_available: event?.seats_available ?? "",
  });
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value });

  async function submit(e) {
    e.preventDefault();
    setError("");
    setBusy(true);
    try {
      const body = {
        ...form,
        date_time: fromLocalInput(form.date_time),
        ticket_price: Number(form.ticket_price),
        seats_available: Number(form.seats_available),
      };
      await api(editing ? `/api/events/${event.id}` : "/api/events", {
        method: editing ? "PUT" : "POST",
        body,
      });
      onSaved(editing ? "Event updated" : "Event created");
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center overflow-y-auto bg-black/50 p-4">
      <form onSubmit={submit} className="w-full max-w-lg rounded-2xl bg-white p-6 shadow-xl">
        <h2 className="text-lg font-bold">{editing ? "Edit event" : "Add event"}</h2>

        <div className="mt-4 grid grid-cols-1 gap-4 sm:grid-cols-2">
          <div>
            <label className="label">Event code</label>
            <input className="input" value={form.event_code} onChange={set("event_code")} required />
          </div>
          <div>
            <label className="label">Category</label>
            <select className="input" value={form.category} onChange={set("category")}>
              {CATEGORIES.map((c) => <option key={c} value={c}>{c}</option>)}
            </select>
          </div>
          <div className="sm:col-span-2">
            <label className="label">Name</label>
            <input className="input" value={form.name} onChange={set("name")} required />
          </div>
          <div className="sm:col-span-2">
            <label className="label">Venue</label>
            <input className="input" value={form.venue} onChange={set("venue")} required />
          </div>
          <div className="sm:col-span-2">
            <label className="label">Date & time</label>
            <input type="datetime-local" className="input" value={form.date_time} onChange={set("date_time")} required />
          </div>
          <div>
            <label className="label">Ticket price (₹)</label>
            <input type="number" min="0" step="0.01" className="input" value={form.ticket_price} onChange={set("ticket_price")} required />
          </div>
          <div>
            <label className="label">Seats available</label>
            <input type="number" min="0" step="1" className="input" value={form.seats_available} onChange={set("seats_available")} required />
          </div>
        </div>

        {error && <p className="mt-4 rounded-lg bg-rose-50 px-3 py-2 text-sm text-rose-700">{error}</p>}

        <div className="mt-5 flex justify-end gap-2">
          <button type="button" className="btn btn-ghost" onClick={onClose}>Cancel</button>
          <button className="btn btn-primary" disabled={busy}>{busy ? "Saving..." : "Save"}</button>
        </div>
      </form>
    </div>
  );
}