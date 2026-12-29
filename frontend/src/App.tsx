import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import AppSidebar from "./components/layout/app-sidebar";
import AppHeader from "./components/layout/app-header";
import Overview from "./pages/overview";
import Incidents from "./pages/incidents";
import IncidentDetails from "./pages/incident-details";
import PlaceholderPage from "./pages/placeholder-page";
import Login from "./pages/login";
import Register from "./pages/register";

function AppLayout() {
  return (
    <div className="flex h-screen overflow-hidden bg-[#0c0d11] text-zinc-100">
      <AppSidebar />

      <div className="flex min-w-0 flex-1 flex-col overflow-hidden">
        <AppHeader />

        <main className="flex-1 overflow-y-auto">
          <Routes>
            <Route path="/" element={<Overview />} />
            <Route path="/incidents" element={<Incidents />} />
            <Route path="/incidents/:id" element={<IncidentDetails />} />

            <Route
              path="/logs"
              element={
                <PlaceholderPage
                  title="Log Explorer"
                  description="Search, filter, and analyze application logs across your incidents."
                />
              }
            />

            <Route
              path="/investigations"
              element={
                <PlaceholderPage
                  title="AI Investigations"
                  description="Explore root-cause analysis, evidence, and AI-generated recommendations."
                />
              }
            />

            <Route
              path="/approvals"
              element={
                <PlaceholderPage
                  title="Approval Center"
                  description="Review and manage pending investigation approval requests."
                />
              }
            />

            <Route
              path="/workflows"
              element={
                <PlaceholderPage
                  title="Workflows"
                  description="Explore incident response workflows and automation."
                />
              }
            />

            <Route
              path="/settings"
              element={
                <PlaceholderPage
                  title="Settings"
                  description="Manage your FaultLens workspace and account preferences."
                />
              }
            />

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