import { Suspense, lazy } from "react";
import { NavLink, Route, Routes } from "react-router-dom";
import UploadPage from "@/pages/UploadPage";
import JobsDashboard from "@/pages/JobsDashboard";

const ViewerPage = lazy(() => import("@/pages/ViewerPage"));

function NavItem({ to, children }: { to: string; children: React.ReactNode }) {
  return (
    <NavLink
      to={to}
      className={({ isActive }) =>
        `px-4 py-2 rounded-lg text-sm font-medium transition-colors ${
          isActive
            ? "bg-accent text-white"
            : "text-slate-300 hover:bg-surface-elevated hover:text-white"
        }`
      }
    >
      {children}
    </NavLink>
  );
}

export default function App() {
  return (
    <div className="min-h-screen flex flex-col">
      <header className="border-b border-surface-border bg-surface-elevated/80 backdrop-blur sticky top-0 z-50">
        <div className="max-w-7xl mx-auto px-6 py-4 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="w-9 h-9 rounded-lg bg-gradient-to-br from-accent to-cyan-500 flex items-center justify-center font-bold text-sm">
              PC
            </div>
            <div>
              <h1 className="text-lg font-semibold tracking-tight">PointCloud Converter</h1>
              <p className="text-xs text-slate-400">LAZ → Web-ready Potree octree</p>
            </div>
          </div>
          <nav className="flex gap-2">
            <NavItem to="/">Upload</NavItem>
            <NavItem to="/jobs">Jobs</NavItem>
          </nav>
        </div>
      </header>

      <main className="flex-1">
        <Routes>
          <Route path="/" element={<UploadPage />} />
          <Route path="/jobs" element={<JobsDashboard />} />
          <Route
            path="/viewer/:jobId"
            element={
              <Suspense
                fallback={
                  <p className="p-8 text-slate-400 text-center">Loading viewer...</p>
                }
              >
                <ViewerPage />
              </Suspense>
            }
          />
        </Routes>
      </main>
    </div>
  );
}
