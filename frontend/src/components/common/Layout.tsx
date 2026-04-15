import { Outlet, NavLink } from "react-router-dom";
import { useTheme } from "@/hooks/useTheme";
import {
  Shield,
  AlertTriangle,
  Search,
  FileCode,
  Target,
  FileText,
  BookOpen,
  Sun,
  Moon,
  Gauge,
  LayoutDashboard,
  FileBarChart,
  Settings,
} from "lucide-react";

const navItems = [
  { to: "/", icon: LayoutDashboard, label: "Dashboard" },
  { to: "/triage", icon: AlertTriangle, label: "Alert Triage" },
  { to: "/ioc", icon: Search, label: "IoC Enrichment" },
  { to: "/rules", icon: FileCode, label: "Detection Rules" },
  { to: "/mitre", icon: Target, label: "MITRE ATT&CK" },
  { to: "/logs", icon: FileText, label: "Log Parser" },
  { to: "/reports", icon: FileBarChart, label: "Reports" },
  { to: "/playbooks", icon: BookOpen, label: "Playbooks" },
  { to: "/severity", icon: Gauge, label: "Severity" },
];

export default function Layout() {
  const { theme, toggleTheme } = useTheme();

  return (
    <div className="flex h-screen overflow-hidden">
      {/* Sidebar */}
      <aside className="w-64 border-r border-border bg-card flex flex-col">
        {/* Logo */}
        <div className="flex items-center gap-3 px-6 py-5 border-b border-border">
          <Shield className="h-7 w-7 text-primary" />
          <div>
            <h1 className="text-lg font-bold tracking-tight">SOC AI Toolkit</h1>
            <p className="text-xs text-muted-foreground">v0.1.0</p>
          </div>
        </div>

        {/* Navigation */}
        <nav className="flex-1 py-4 px-3 space-y-1 overflow-y-auto">
          {navItems.map(({ to, icon: Icon, label }) => (
            <NavLink
              key={to}
              to={to}
              end={to === "/"}
              className={({ isActive }) =>
                `flex items-center gap-3 px-3 py-2.5 rounded-md text-sm font-medium transition-colors ${
                  isActive
                    ? "bg-primary/10 text-primary"
                    : "text-muted-foreground hover:text-foreground hover:bg-accent"
                }`
              }
            >
              <Icon className="h-4 w-4" />
              {label}
            </NavLink>
          ))}
        </nav>

        {/* Settings link */}
        <div className="px-3 pb-2">
          <NavLink
            to="/settings"
            className={({ isActive }) =>
              `flex items-center gap-3 px-3 py-2.5 rounded-md text-sm font-medium transition-colors ${
                isActive
                  ? "bg-primary/10 text-primary"
                  : "text-muted-foreground hover:text-foreground hover:bg-accent"
              }`
            }
          >
            <Settings className="h-4 w-4" />
            Settings
          </NavLink>
        </div>

        {/* Footer */}
        <div className="border-t border-border p-4 flex items-center justify-between">
          <span className="text-xs text-muted-foreground">AI: Ollama</span>
          <button
            onClick={toggleTheme}
            className="p-2 rounded-md hover:bg-accent transition-colors"
            aria-label="Toggle theme"
          >
            {theme === "dark" ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
          </button>
        </div>
      </aside>

      {/* Main content */}
      <main className="flex-1 overflow-y-auto">
        <div className="p-8">
          <Outlet />
        </div>
      </main>
    </div>
  );
}
