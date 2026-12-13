import { BrowserRouter, Navigate, Outlet, Route, Routes } from "react-router-dom";
import { AuthProvider, useAuth } from "./AuthContext";
import Navbar from "./components/Navbar";
import Admin from "./pages/Admin";
import Auth from "./pages/Auth";
import Events from "./pages/Events";
import MyBookings from "./pages/MyBookings";

/** Layout for logged-in pages; redirects to /login otherwise. */
function Protected({ adminOnly = false }) {
  const { user } = useAuth();
  if (!user) return <Navigate to="/login" replace />;
  if (adminOnly && user.role !== "admin") return <Navigate to="/" replace />;
  return (
    <>
      <div className="bg-aurora" />
      <Navbar />
      <main className="mx-auto max-w-6xl px-4 pb-16 pt-8">
        <Outlet />
      </main>
    </>
  );
}

export default function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <Routes>
          <Route path="/login" element={<Auth mode="login" />} />
          <Route path="/register" element={<Auth mode="register" />} />
          <Route element={<Protected />}>
            <Route path="/" element={<Events />} />
            <Route path="/bookings" element={<MyBookings />} />
          </Route>
          <Route element={<Protected adminOnly />}>
            <Route path="/admin" element={<Admin />} />
          </Route>
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </AuthProvider>
    </BrowserRouter>
  );
}