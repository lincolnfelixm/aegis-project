import { Routes, Route } from "react-router-dom";
import { ThemeProvider } from "@/hooks/useTheme";
import ErrorBoundary from "@/components/common/ErrorBoundary";
import Layout from "@/components/common/Layout";
import DashboardPage from "@/components/dashboard/DashboardPage";
import TriagePage from "@/components/triage/TriagePage";
import IoCPage from "@/components/ioc/IoCPage";
import RulesPage from "@/components/rules/RulesPage";
import MitrePage from "@/components/mitre/MitrePage";
import LogsPage from "@/components/logs/LogsPage";
import ReportsPage from "@/components/reports/ReportsPage";
import PlaybooksPage from "@/components/playbooks/PlaybooksPage";
import SeverityPage from "@/components/severity/SeverityPage";
import SettingsPage from "@/components/settings/SettingsPage";

export default function App() {
  return (
    <ThemeProvider>
      <ErrorBoundary>
        <Routes>
          <Route path="/" element={<Layout />}>
            <Route index element={<DashboardPage />} />
            <Route path="triage" element={<TriagePage />} />
            <Route path="ioc" element={<IoCPage />} />
            <Route path="rules" element={<RulesPage />} />
            <Route path="mitre" element={<MitrePage />} />
            <Route path="logs" element={<LogsPage />} />
            <Route path="reports" element={<ReportsPage />} />
            <Route path="playbooks" element={<PlaybooksPage />} />
            <Route path="severity" element={<SeverityPage />} />
            <Route path="settings" element={<SettingsPage />} />
            <Route path="*" element={<NotFound />} />
          </Route>
        </Routes>
      </ErrorBoundary>
    </ThemeProvider>
  );
}

function NotFound() {
  return (
    <div className="flex flex-col items-center justify-center h-[60vh] text-muted-foreground">
      <h2 className="text-4xl font-bold mb-2">404</h2>
      <p>Page not found</p>
    </div>
  );
}
