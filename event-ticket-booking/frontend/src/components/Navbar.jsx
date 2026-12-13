import { NavLink, useNavigate } from "react-router-dom";
import { useAuth } from "../AuthContext";

export default function Navbar() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();

  const link = ({ isActive }) =>
    `rounded-lg px-3 py-1.5 text-sm font-medium transition ${
      isActive ? "bg-white/10 text-white" : "text-slate-400 hover:text-white"
    }`;

  return (
    <header className="sticky top-4 z-40 mx-auto mt-4 max-w-6xl px-4">
      <div className="glass flex flex-wrap items-center justify-between gap-3 px-4 py-2.5">
        <div className="flex items-center gap-2 font-display text-lg font-extrabold">
          <span className="grid h-8 w-8 place-items-center rounded-lg bg-gradient-to-br from-pink-500 to-violet-600">
            🎟️
          </span>
          <span className="text-gradient">TicketHub</span>
        </div>

        <nav className="flex flex-wrap items-center gap-1">
          <NavLink to="/" end className={link}>Events</NavLink>
          <NavLink to="/bookings" className={link}>My Tickets</NavLink>
          {user.role === "admin" && <NavLink to="/admin" className={link}>Admin</NavLink>}
        </nav>

        <div className="flex items-center gap-3">
          <div className="hidden items-center gap-2 sm:flex">
            <span className="grid h-8 w-8 place-items-center rounded-full bg-gradient-to-br from-cyan-400 to-violet-500 text-sm font-bold text-white">
              {user.name?.[0]?.toUpperCase()}
            </span>
            <span className="text-sm text-slate-300">{user.name}</span>
          </div>
          <button className="btn btn-ghost" onClick={() => { logout(); navigate("/login"); }}>
            Logout
          </button>
        </div>
      </div>
    </header>
  );
}