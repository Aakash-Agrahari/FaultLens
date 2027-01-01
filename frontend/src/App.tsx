import { useEffect, useState } from "react";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import AppSidebar from "./components/layout/app-sidebar";
import AppHeader from "./components/layout/app-header";
import Overview from "./pages/overview";
import Incidents from "./pages/incidents";
import IncidentDetails from "./pages/incident-details";
import PlaceholderPage from "./pages/placeholder-page";
import Login from "./pages/login";
import Register from "./pages/register";
import Logs from "./pages/logs";
import Investigations from "./pages/investigations";
import Approvals from "./pages/approvals";
import Settings from "@/pages/settings";
import { authService } from "@/services/auth.service";
import type { User } from "@/types/api";

function AppLayout() {
  const [user, setUser] = useState<User | null>(null);

  useEffect(() => {
    let active = true;

    const loadUser = async () => {
      try {
        const currentUser = await authService.getCurrentUser();

        if (active) {
          setUser(currentUser);
        }
      } catch {
        if (active) {
          authService.logout();
          window.location.replace("/login");
        }
      }
    };

    void loadUser();

    return () => {
      active = false;
    };
  }, []);

  return (
    <div className="flex h-screen overflow-hidden bg-[#0c0d11] text-zinc-100">
      <AppSidebar user={user} />

      <div className="flex min-w-0 flex-1 flex-col overflow-hidden">
        <AppHeader user={user} />

        <main className="flex-1 overflow-y-auto">
          <Routes>
            <Route path="/" element={<Overview />} />
            <Route path="/incidents" element={<Incidents />} />
            <Route path="/incidents/:id" element={<IncidentDetails />} />
            <Route path="/logs" element={<Logs />} />
            <Route path="/investigations" element={<Investigations />} />
            <Route path="/approvals" element={<Approvals />} />

            <Route
              path="/workflows"
              element={
                <PlaceholderPage
                  title="Workflows"
                  description="Explore incident response workflows and automation."
                />
              }
            />

            <Route path="/settings" element={<Settings />} />

            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </main>
      </div>
    </div>
  );
}

function ProtectedApp() {
  const token = sessionStorage.getItem("faultlens_access_token");

  if (!token) {
    return <Navigate to="/login" replace />;
  }

  return <AppLayout />;
}

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/login" element={<Login />} />
        <Route path="/register" element={<Register />} />
        <Route path="/*" element={<ProtectedApp />} />
      </Routes>
    </BrowserRouter>
  );
}