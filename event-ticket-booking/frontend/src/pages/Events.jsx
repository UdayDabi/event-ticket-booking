import { useCallback, useEffect, useState } from "react";
import { api } from "../api";
import BookModal from "../components/BookModal";
import { themeOf } from "../theme";
import { CATEGORIES, formatDate, hasStarted, money, timeUntil } from "../utils";

const EMPTY = { name: "", venue: "", category: "", min_price: "", max_price: "", date_from: "", date_to: "" };

export default function Events() {
  const [filters, setFilters] = useState(EMPTY);
  const [showMore, setShowMore] = useState(false);
  const [events, setEvents] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [booking, setBooking] = useState(null);

  const load = useCallback(async (f) => {
    setLoading(true);
    setError("");
    try {
      const params = {
        ...f,
        // Date inputs give local dates; send them as full-day UTC instants.
        date_from: f.date_from ? new Date(f.date_from + "T00:00:00").toISOString() : "",
        date_to: f.date_to ? new Date(f.date_to + "T23:59:59").toISOString() : "",
      };
      setEvents(await api("/api/events/search", { params }));
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { load(EMPTY); }, [load]);

  const set = (k) => (e) => setFilters({ ...filters, [k]: e.target.value });

  function pickCategory(c) {
    const next = { ...filters, category: c };
    setFilters(next);
    load(next);
  }

  function reset() {
    setFilters(EMPTY);
    load(EMPTY);
  }

  return (
    <div>
      {/* Hero + search */}
      <section className="glass animate-fade-up relative overflow-hidden p-8 sm:p-12">
        <div className="pointer-events-none absolute -right-10 -top-10 h-56 w-56 rounded-full bg-fuchsia-500/30 blur-3xl" />
        <div className="pointer-events-none absolute -bottom-16 left-1/3 h-56 w-56 rounded-full bg-cyan-400/20 blur-3xl" />
        <p className="relative text-xs font-semibold uppercase tracking-[0.3em] text-fuchsia-300">
          Live · Loud · Unforgettable
        </p>
        <h1 className="relative mt-3 font-display text-4xl font-extrabold leading-tight sm:text-6xl">
          Your next <span className="text-gradient">night out</span>
          <br />starts here.
        </h1>

        <form
          onSubmit={(e) => { e.preventDefault(); load(filters); }}
          className="relative mt-8 space-y-4"
        >
          <div className="flex flex-col gap-3 sm:flex-row">
            <input
              className="input py-3 text-base" placeholder="🔍  Search events by name..."
              value={filters.name} onChange={set("name")}
            />
            <button className="btn btn-primary px-8">Search</button>
            <button type="button" className="btn btn-ghost" onClick={() => setShowMore(!showMore)}>
              {showMore ? "Hide filters" : "More filters"}
            </button>
          </div>

          <div className="flex flex-wrap gap-2">
            {["", ...CATEGORIES].map((c) => (
              <button
                key={c || "all"} type="button" onClick={() => pickCategory(c)}
                className={`rounded-full border px-4 py-1.5 text-sm font-semibold capitalize transition ${
                  filters.category === c
                    ? "border-transparent bg-gradient-to-r from-pink-500 to-violet-600 text-white"
                    : "border-white/10 text-slate-300 hover:bg-white/10"
                }`}
              >
                {c ? `${themeOf(c).emoji} ${c}` : "✨ All"}
              </button>
            ))}
          </div>

          {showMore && (
            <div className="grid grid-cols-2 gap-3 pt-2 lg:grid-cols-5">
              <div className="col-span-2 lg:col-span-1"><label className="label">Venue</label><input className="input" value={filters.venue} onChange={set("venue")} /></div>
              <div><label className="label">Min ₹</label><input type="number" min="0" className="input" value={filters.min_price} onChange={set("min_price")} /></div>
              <div><label className="label">Max ₹</label><input type="number" min="0" className="input" value={filters.max_price} onChange={set("max_price")} /></div>
              <div><label className="label">From</label><input type="date" className="input" value={filters.date_from} onChange={set("date_from")} /></div>
              <div><label className="label">To</label><input type="date" className="input" value={filters.date_to} onChange={set("date_to")} /></div>
              <div className="col-span-2 lg:col-span-5">
                <button type="button" className="btn btn-ghost" onClick={reset}>Reset all</button>
              </div>
            </div>
          )}
        </form>
      </section>

      {notice && <p className="mt-5 rounded-xl bg-emerald-50 px-4 py-2 text-sm text-emerald-700">{notice}</p>}
      {error && <p className="mt-5 rounded-xl bg-rose-50 px-4 py-2 text-sm text-rose-700">{error}</p>}

      <h2 className="mt-10 font-display text-xl font-bold">
        Upcoming events <span className="text-sm font-normal text-slate-500">({events.length})</span>
      </h2>

      {loading ? (
        <div className="mt-5 grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
          {[0, 1, 2].map((i) => <div key={i} className="glass h-96 animate-pulse" />)}
        </div>
      ) : events.length === 0 ? (
        <div className="glass mt-5 p-12 text-center text-slate-400">
          <div className="text-5xl">🎭</div>
          <p className="mt-3">No events found. Try different filters.</p>
        </div>
      ) : (
        <div className="mt-5 grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-3">
          {events.map((ev, i) => {
            const t = themeOf(ev.category);
            const soldOut = ev.seats_available === 0;
            const started = hasStarted(ev.date_time);
            const low = !soldOut && ev.seats_available <= 10;
            return (
              <div key={ev.id} className="ticket-wrap animate-fade-up" style={{ animationDelay: `${i * 70}ms` }}>
                <div className="ticket-v flex h-full flex-col bg-[#13131f]">
                  {/* Art banner */}
                  <div className={`relative flex h-36 items-end bg-gradient-to-br ${t.grad} p-4`}>
                    <span className="absolute right-3 top-1 select-none text-7xl opacity-30">{t.emoji}</span>
                    <span className="rounded-full bg-black/35 px-3 py-1 text-xs font-bold capitalize text-white backdrop-blur">
                      {t.emoji} {ev.category}
                    </span>
                    <span className="absolute left-4 top-3 text-xs font-semibold text-white/90">{ev.event_code}</span>
                    <span className="absolute bottom-4 right-4 rounded-full bg-white/90 px-2.5 py-0.5 text-xs font-bold text-slate-900">
                      {timeUntil(ev.date_time)}
                    </span>
                  </div>

                  {/* Details */}
                  <div className="flex-1 p-5">
                    <h3 className="font-display text-lg font-bold leading-snug">{ev.name}</h3>
                    <p className="mt-2 text-sm text-slate-400">📍 {ev.venue}</p>
                    <p className="text-sm text-slate-400">🗓️ {formatDate(ev.date_time)}</p>
                  </div>

                  {/* Stub */}
                  <div className="flex h-[92px] items-center justify-between border-t-2 border-dashed border-white/15 px-5">
                    <div>
                      <div className="font-display text-xl font-extrabold text-gradient">{money(ev.ticket_price)}</div>
                      <div className={`text-xs ${soldOut ? "text-rose-400" : low ? "animate-pulse font-semibold text-amber-400" : "text-slate-500"}`}>
                        {soldOut ? "Sold out" : low ? `Only ${ev.seats_available} left!` : `${ev.seats_available} seats left`}
                      </div>
                    </div>
                    <button className="btn btn-primary" disabled={soldOut || started} onClick={() => setBooking(ev)}>
                      {soldOut ? "Sold out" : started ? "Started" : "Book"}
                    </button>
                  </div>
                </div>
              </div>
            );
          })}
        </div>
      )}

      {booking && (
        <BookModal
          event={booking}
          onClose={() => setBooking(null)}
          onBooked={(msg) => { setBooking(null); setNotice(msg); load(filters); }}
        />
      )}
    </div>
  );
}