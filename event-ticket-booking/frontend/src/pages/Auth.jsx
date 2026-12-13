import { useState } from "react";
import { Link, Navigate, useNavigate } from "react-router-dom";
import { useAuth } from "../AuthContext";

export default function Auth({ mode }) {
  const isLogin = mode === "login";
  const { user, login, register } = useAuth();
  const navigate = useNavigate();
  const [form, setForm] = useState({ name: "", email: "", password: "" });
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  if (user) return <Navigate to="/" replace />;

  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value });

  async function submit(e) {
    e.preventDefault();
    setError("");
    setBusy(true);
    try {
      if (isLogin) await login(form.email, form.password);
      else await register(form.name, form.email, form.password);
      navigate("/");
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="grid min-h-screen lg:grid-cols-2">
      <div className="bg-aurora" />

      {/* Left: brand + floating ticket (desktop only) */}
      <div className="relative hidden flex-col items-center justify-center gap-10 p-12 lg:flex">
        <div className="animate-float">
          <div className="ticket-h flex w-[420px] bg-gradient-to-br from-fuchsia-500 via-violet-600 to-indigo-700 text-white">
            <div className="flex-1 p-6">
              <p className="text-xs font-semibold uppercase tracking-[0.3em] text-white/70">Admit one</p>
              <h3 className="mt-2 font-display text-2xl font-extrabold">Neon Nights Live</h3>
              <p className="mt-1 text-sm text-white/80">📍 City Arena · Sat 9:00 PM</p>
            </div>
            <div className="flex w-[170px] flex-col items-center justify-center gap-3 border-l-2 border-dashed border-white/40 p-4">
              <div className="barcode h-10 w-full" />
              <span className="font-display text-xl font-bold">₹999</span>
            </div>
          </div>
        </div>
        <div className="text-center">
          <h2 className="font-display text-4xl font-extrabold leading-tight">
            Live moments,<br /><span className="text-gradient">one tap away.</span>
          </h2>
          <p className="mt-3 text-slate-400">Concerts, conferences, sports and theatre. Book in seconds.</p>
        </div>
      </div>

      {/* Right: form */}
      <div className="flex items-center justify-center p-4">
        <form onSubmit={submit} className="glass animate-fade-up w-full max-w-sm p-8">
          <div className="text-center">
            <div className="text-4xl">🎟️</div>
            <h1 className="mt-2 font-display text-2xl font-extrabold">
              <span className="text-gradient">TicketHub</span>
            </h1>
            <p className="mt-1 text-sm text-slate-400">
              {isLogin ? "Welcome back! Log in to continue." : "Create your account in seconds."}
            </p>
          </div>

          <div className="mt-6 space-y-4">
            {!isLogin && (
              <div>
                <label className="label">Name</label>
                <input className="input" value={form.name} onChange={set("name")} required />
              </div>
            )}
            <div>
              <label className="label">Email</label>
              <input type="email" className="input" value={form.email} onChange={set("email")} required />
            </div>
            <div>
              <label className="label">Password</label>
              <input type="password" className="input" minLength={isLogin ? undefined : 8}
                value={form.password} onChange={set("password")} required />
              {!isLogin && <p className="mt-1 text-xs text-slate-500">At least 8 characters</p>}
            </div>
          </div>

          {error && <p className="mt-4 rounded-xl bg-rose-50 px-3 py-2 text-sm text-rose-700">{error}</p>}

          <button className="btn btn-primary mt-6 w-full py-2.5" disabled={busy}>
            {busy ? "Please wait..." : isLogin ? "Log in" : "Sign up"}
          </button>

          <p className="mt-5 text-center text-sm text-slate-400">
            {isLogin ? "New here? " : "Already have an account? "}
            <Link className="font-semibold text-violet-300 hover:underline" to={isLogin ? "/register" : "/login"}>
              {isLogin ? "Create an account" : "Log in"}
            </Link>
          </p>
        </form>
      </div>
    </div>
  );
}