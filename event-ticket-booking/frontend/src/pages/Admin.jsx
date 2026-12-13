import { useCallback, useEffect, useState } from "react";
import { api } from "../api";
import EventFormModal from "../components/EventFormModal";
import { formatDate, money } from "../utils";

export default function Admin() {
  const [events, setEvents] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [form, setForm] = useState(null); // null = closed, {} = new, event = edit
  const [seats, setSeats] = useState({}); // per-event "add seats" input

  const load = useCallback(async () => {
    try {
      setEvents(await api("/api/events"));
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { load(); }, [load]);

  async function run(action, successMsg) {
    setError("");
    setNotice("");
    try {
      await action();
      setNotice(successMsg);
      load();
    } catch (err) {
      setError(err.message);
    }
  }

  const remove = (ev) =>
    window.confirm(`Delete "${ev.name}"?`) &&
    run(() => api(`/api/events/${ev.id}`, { method: "DELETE" }), "Event deleted");

  const addSeats = (ev) =>
    run(async () => {
      await api(`/api/events/${ev.id}/add-seats`, { method: "POST", body: { seats: Number(seats[ev.id]) } });
      setSeats({ ...seats, [ev.id]: "" });
    }, "Seats added");

  return (
    <div>
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold">Admin panel</h1>
          <p className="text-sm text-slate-500">Manage upcoming events.</p>
        </div>
        <button className="btn btn-primary" onClick={() => setForm({})}>+ Add event</button>
      </div>

      {notice && <p className="mt-4 rounded-lg bg-emerald-50 px-4 py-2 text-sm text-emerald-700">{notice}</p>}
      {error && <p className="mt-4 rounded-lg bg-rose-50 px-4 py-2 text-sm text-rose-700">{error}</p>}

      {loading ? (
        <p className="mt-10 text-center text-slate-500">Loading...</p>
      ) : events.length === 0 ? (
        <p className="mt-10 text-center text-slate-500">No upcoming events. Add one!</p>
      ) : (
        <div className="mt-6 space-y-4">
          {events.map((ev) => (
            <div key={ev.id} className="rounded-2xl bg-white p-5 shadow-sm">
              <div className="flex flex-col gap-3 lg:flex-row lg:items-center lg:justify-between">
                <div>
                  <h3 className="text-lg font-bold">
                    {ev.name} <span className="text-xs font-normal text-slate-400">({ev.event_code})</span>
                  </h3>
                  <p className="text-sm text-slate-500">
                    {ev.category} · 📍 {ev.venue} · 🗓️ {formatDate(ev.date_time)}
                  </p>
                  <p className="text-sm text-slate-500">
                    {money(ev.ticket_price)} · <b>{ev.seats_available}</b> seats left
                  </p>
                </div>
                <div className="flex flex-wrap items-center gap-2">
                  <input
                    type="number" min="1" placeholder="+ seats" className="input w-24"
                    value={seats[ev.id] ?? ""} onChange={(e) => setSeats({ ...seats, [ev.id]: e.target.value })}
                  />
                  <button className="btn btn-ghost" disabled={!seats[ev.id]} onClick={() => addSeats(ev)}>Add seats</button>
                  <button className="btn btn-ghost" onClick={() => setForm(ev)}>Edit</button>
                  <button className="btn btn-danger" onClick={() => remove(ev)}>Delete</button>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}

      {form && (
        <EventFormModal
          event={form.id ? form : null}
          onClose={() => setForm(null)}
          onSaved={(msg) => { setForm(null); setNotice(msg); load(); }}
        />
      )}
    </div>
  );
}