import { useEffect, useState } from "react";
import { HashRouter, Navigate, Route, Routes } from "react-router-dom";
import Layout from "./components/Layout";
import { getToken } from "./lib/api";
import Assistant from "./pages/Assistant";
import Courses from "./pages/Courses";
import Dashboard from "./pages/Dashboard";
import Finance from "./pages/Finance";
import Login from "./pages/Login";
import Notes from "./pages/Notes";
import Plans from "./pages/Plans";
import Reminders from "./pages/Reminders";
import Reports from "./pages/Reports";
import Schedule from "./pages/Schedule";
import SettingsPage from "./pages/Settings";
import Wishlist from "./pages/Wishlist";

export default function App() {
  const [authed, setAuthed] = useState(!!getToken());

  useEffect(() => {
    const out = () => setAuthed(false);
    window.addEventListener("mb-logout", out);
    return () => window.removeEventListener("mb-logout", out);
  }, []);

  if (!authed) return <Login onLogin={() => setAuthed(true)} />;

  return (
    <HashRouter>
      <Routes>
        <Route element={<Layout />}>
          <Route index element={<Dashboard />} />
          <Route path="assistant" element={<Assistant />} />
          <Route path="finance" element={<Finance />} />
          <Route path="plans" element={<Plans />} />
          <Route path="schedule" element={<Schedule />} />
          <Route path="reminders" element={<Reminders />} />
          <Route path="notes" element={<Notes />} />
          <Route path="wishlist" element={<Wishlist />} />
          <Route path="courses" element={<Courses />} />
          <Route path="reports" element={<Reports />} />
          <Route path="settings" element={<SettingsPage />} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Route>
      </Routes>
    </HashRouter>
  );
}
