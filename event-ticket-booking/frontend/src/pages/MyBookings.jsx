import { useCallback, useEffect, useState } from "react";
import { api } from "../api";
import { themeOf } from "../theme";
import { formatDate, hasStarted, money, timeUntil } from "../utils";

export default function MyBookings() {
  const [bookings, setBookings] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  const load = useCallback(async () => {
    try {
      setBookings(await api("/api/bookings/me"));
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { load(); }, [load]);

  async function cancel(b) {
    if (!window.confirm(`Cancel your booking for ${b.event.name}?`)) return;
    setError("");
    setNotice("");
    try {
      await api(`/api/bookings/${b.id}/cancel`, { method: "POST" });
      setNotice("Booking cancelled. Your seats were released.");
      load();
    } catch (err) {
      setError(err.message);
    }
  }

  return (
    <div>
      <h1 className="font-display text-3xl font-extrabold">
        My <span className="text-gradient">tickets</span>
      </h1>

      {notice && <p className="mt-4 rounded-xl bg-emerald-50 px-4 py-2 text-sm text-emerald-700">{notice}</p>}
      {error && <p className="mt-4 rounded-xl bg-rose-50 px-4 py-2 text-sm text-rose-700">{error}</p>}

      {loading ? (
        <p className="mt-10 text-center text-slate-500">Loading...</p>
      ) : bookings.length === 0 ? (
        <div className="glass mt-6 p-12 text-center text-slate-400">
          <div className="text-5xl">🎟️</div>
          <p className="mt-3">No tickets yet. Go grab some!</p>
        </div>
      ) : (
        <div className="mt-6 space-y-5">
          {bookings.map((b, i) => {
            const t = themeOf(b.event.category);
            const cancelled = b.status === "cancelled";
            const cancellable = !cancelled && !hasStarted(b.event.date_time);
            return (
              <div key={b.id} className="ticket-wrap animate-fade-up" style={{ animationDelay: `${i * 70}ms` }}>
                <div className={`ticket-h flex bg-[#13131f] ${cancelled ? "opacity-60 grayscale" : ""}`}>
                  <div className={`w-2 shrink-0 bg-gradient-to-b ${t.grad}`} />

                  <div className="flex-1 p-5">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="text-xl">{t.emoji}</span>
                      <h3 className="font-display text-lg font-bold">{b.event.name}</h3>
                    </div>
                    <p className="mt-2 text-sm text-slate-400">📍 {b.event.venue}</p>
                    <p className="text-sm text-slate-400">🗓️ {formatDate(b.event.date_time)}</p>
                    <p className="mt-2 text-xs text-slate-500">
                      Booking #{b.id} · {b.tickets} ticket(s) · Booked {formatDate(b.booked_at)}
                    </p>
                    {!cancelled && (
                      <span className="mt-2 inline-block rounded-full bg-emerald-500/15 px-3 py-0.5 text-xs font-semibold text-emerald-300">
                        ● Confirmed · {timeUntil(b.event.date_time)}
                      </span>
                    )}
                  </div>

                  {/* Stub */}
                  <div className="flex w-[170px] shrink-0 flex-col items-center justify-center gap-2 border-l-2 border-dashed border-white/15 p-4 text-center">
                    {cancelled ? (
                      <span className="-rotate-12 rounded-md border-2 border-rose-400 px-2 py-1 text-xs font-extrabold tracking-widest text-rose-400">
                        CANCELLED
                      </span>
                    ) : (
                      <div className="barcode h-9 w-full" />
                    )}
                    <div className="font-display text-xl font-extrabold">{money(b.total_price)}</div>
                    {cancellable && (
                      <button className="btn btn-danger px-3 py-1 text-xs" onClick={() => cancel(b)}>Cancel</button>
                    )}
                  </div>
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}