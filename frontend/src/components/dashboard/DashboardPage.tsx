import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  AlertTriangle, Search, FileCode, Shield, Cpu, Target, FileText,
  BookOpen, Gauge, FileBarChart,
  CheckCircle, XCircle, Loader2, TrendingUp, ArrowRight,
} from "lucide-react";
import { healthApi } from "@/lib/api";

interface Metrics {
  alerts_submitted: number;
  triages_completed: number;
  iocs_enriched: number;
  rules_created: number;
  feedback: { agree: number; disagree: number };
}

interface CloudProviderStatus {
  configured: boolean;
  model: string;
}

interface AIStatus {
  routing_strategy: string;
  active_cloud_provider: string;
  ollama: { available: boolean; model: string; base_url: string };
  anthropic: CloudProviderStatus;
  openai: CloudProviderStatus;
  gemini: CloudProviderStatus;
}

const MODULES = [
  { name: "Alert Triage", path: "/triage", icon: AlertTriangle, color: "text-orange-500", bg: "bg-orange-500/10", desc: "AI-powered alert analysis with 5W2H framework" },
  { name: "IoC Enrichment", path: "/ioc", icon: Search, color: "text-blue-500", bg: "bg-blue-500/10", desc: "Multi-source OSINT enrichment across 7 providers" },
  { name: "Detection Rules", path: "/rules", icon: FileCode, color: "text-green-500", bg: "bg-green-500/10", desc: "Generate Sigma, YARA-L, KQL, SPL, and EQL rules" },
  { name: "MITRE ATT&CK", path: "/mitre", icon: Target, color: "text-red-500", bg: "bg-red-500/10", desc: "Map behaviors to ATT&CK techniques" },
  { name: "Log Parser", path: "/logs", icon: FileText, color: "text-purple-500", bg: "bg-purple-500/10", desc: "Auto-detect and normalize CEF, JSON, Syslog, XML, CSV" },
  { name: "Reports", path: "/reports", icon: FileBarChart, color: "text-sky-500", bg: "bg-sky-500/10", desc: "Generate professional incident reports" },
  { name: "Playbooks", path: "/playbooks", icon: BookOpen, color: "text-amber-500", bg: "bg-amber-500/10", desc: "Build IR playbooks with escalation matrices" },
  { name: "Severity", path: "/severity", icon: Gauge, color: "text-pink-500", bg: "bg-pink-500/10", desc: "Weighted severity scoring with SLA routing" },
];

function StatCard({
  label, value, icon: Icon, color, loading, subtitle,
}: {
  label: string; value: number | string; icon: React.ElementType; color: string; loading: boolean; subtitle?: string;
}) {
  return (
    <div className="rounded-lg border border-border bg-card p-5 transition-colors hover:border-primary/20">
      <div className="flex items-center justify-between">
        <p className="text-sm text-muted-foreground">{label}</p>
        <Icon className={`h-5 w-5 ${color}`} />
      </div>
      {loading ? (
        <div className="mt-2 h-9 flex items-center">
          <Loader2 className="h-5 w-5 animate-spin text-muted-foreground" />
        </div>
      ) : (
        <>
          <p className="text-3xl font-bold mt-2">{value}</p>
          {subtitle && <p className="text-xs text-muted-foreground mt-1">{subtitle}</p>}
        </>
      )}
    </div>
  );
}

function ProviderStatus({
  name, subtitle, available, loading,
}: {
  name: string; subtitle: string; available: boolean; loading: boolean;
}) {
  return (
    <div className="flex items-center gap-3 p-4 rounded-md bg-accent/50">
      {loading ? (
        <Loader2 className="h-4 w-4 animate-spin text-muted-foreground" />
      ) : available ? (
        <CheckCircle className="h-4 w-4 text-green-500" />
      ) : (
        <XCircle className="h-4 w-4 text-red-400" />
      )}
      <div>
        <p className="font-medium text-sm">{name}</p>
        <p className="text-xs text-muted-foreground">{subtitle}</p>
      </div>
    </div>
  );
}

export default function DashboardPage() {
  const [metrics, setMetrics] = useState<Metrics | null>(null);
  const [aiStatus, setAiStatus] = useState<AIStatus | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    async function fetchData() {
      setLoading(true);
      setError(null);
      try {
        const [healthData, metricsData] = await Promise.allSettled([
          healthApi.check(),
          healthApi.metrics(),
        ]);

        if (healthData.status === "fulfilled") {
          setAiStatus(healthData.value.ai);
        }
        if (metricsData.status === "fulfilled") {
          setMetrics(metricsData.value);
        }
        if (healthData.status === "rejected" && metricsData.status === "rejected") {
          setError("Could not connect to backend. Is the API running?");
        }
      } catch {
        setError("Failed to load dashboard data");
      } finally {
        setLoading(false);
      }
    }
    fetchData();
  }, []);

  const feedbackTotal = (metrics?.feedback.agree ?? 0) + (metrics?.feedback.disagree ?? 0);
  const feedbackAccuracy = feedbackTotal > 0
    ? Math.round(((metrics?.feedback.agree ?? 0) / feedbackTotal) * 100)
    : null;

  return (
    <div className="space-y-8">
      {/* Header */}
      <div className="flex items-end justify-between">
        <div>
          <h1 className="text-3xl font-bold tracking-tight">Dashboard</h1>
          <p className="text-muted-foreground mt-1">SOC AI Toolkit — your security copilot</p>
        </div>
        <span className="text-xs text-muted-foreground px-3 py-1 rounded-full bg-secondary">
          v0.2.0
        </span>
      </div>

      {error && (
        <div className="rounded-md border border-orange-500/30 bg-orange-500/5 p-4 text-sm text-orange-400">
          {error}
        </div>
      )}

      {/* Stats Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard
          label="Alerts Triaged"
          value={metrics?.triages_completed ?? "—"}
          icon={AlertTriangle}
          color="text-orange-500"
          loading={loading}
          subtitle={metrics ? `${metrics.alerts_submitted} submitted` : undefined}
        />
        <StatCard
          label="IoCs Enriched"
          value={metrics?.iocs_enriched ?? "—"}
          icon={Search}
          color="text-blue-500"
          loading={loading}
          subtitle="7 OSINT sources"
        />
        <StatCard
          label="Rules Created"
          value={metrics?.rules_created ?? "—"}
          icon={FileCode}
          color="text-green-500"
          loading={loading}
          subtitle="Sigma + 4 formats"
        />
        <StatCard
          label="AI Accuracy"
          value={feedbackAccuracy !== null ? `${feedbackAccuracy}%` : "—"}
          icon={TrendingUp}
          color="text-purple-500"
          loading={loading}
          subtitle={feedbackTotal > 0 ? `${feedbackTotal} analyst reviews` : undefined}
        />
      </div>

      {/* AI Status + Architecture overview */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2 rounded-lg border border-border bg-card p-6">
          <h2 className="text-lg font-semibold flex items-center gap-2 mb-4">
            <Cpu className="h-5 w-5 text-primary" />
            AI Provider Status
            {aiStatus && (
              <span className="ml-auto text-xs font-normal text-muted-foreground px-2 py-0.5 rounded-full bg-secondary">
                {aiStatus.routing_strategy}
              </span>
            )}
          </h2>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mb-4">
            <ProviderStatus
              name="Ollama (Local)"
              subtitle={aiStatus ? `${aiStatus.ollama.model} — ${aiStatus.ollama.available ? "connected" : "offline"}` : "checking..."}
              available={aiStatus?.ollama.available ?? false}
              loading={loading}
            />
            {(() => {
              if (!aiStatus) {
                return (
                  <ProviderStatus
                    name="Cloud"
                    subtitle="checking..."
                    available={false}
                    loading={loading}
                  />
                );
              }
              const cloudNames: Record<string, string> = { anthropic: "Anthropic Claude", openai: "OpenAI ChatGPT", gemini: "Google Gemini" };
              const active = aiStatus.active_cloud_provider || "anthropic";
              const cloud = aiStatus[active as keyof AIStatus] as CloudProviderStatus | undefined;
              return (
                <ProviderStatus
                  name={`${cloudNames[active] ?? active} (Cloud)`}
                  subtitle={cloud ? `${cloud.model} — ${cloud.configured ? "configured" : "no API key"}` : "unknown"}
                  available={cloud?.configured ?? false}
                  loading={loading}
                />
              );
            })()}
          </div>
          <div className="rounded-md bg-accent/30 p-3 text-xs text-muted-foreground leading-relaxed">
            <strong className="text-foreground">Routing logic:</strong> Simple tasks (classify, extract, map) run on Ollama locally. Complex tasks (triage, generate, report) route to the selected cloud provider. If either provider is unavailable, the router automatically falls back.
          </div>
        </div>

        {/* Stack summary */}
        <div className="rounded-lg border border-border bg-card p-6">
          <h2 className="text-sm font-semibold mb-3">Tech Stack</h2>
          <div className="space-y-2.5">
            {[
              { label: "Backend", value: "FastAPI + Python 3.12" },
              { label: "Frontend", value: "React 18 + TypeScript" },
              { label: "AI (Local)", value: "Ollama (llama3.1 8B)" },
              { label: "AI (Cloud)", value: aiStatus ? { anthropic: "Anthropic Claude", openai: "OpenAI ChatGPT", gemini: "Google Gemini" }[aiStatus.active_cloud_provider] ?? "Anthropic Claude" : "Anthropic Claude" },
              { label: "Database", value: "PostgreSQL 16" },
              { label: "Cache", value: "Redis 7" },
              { label: "Storage", value: "MinIO (S3)" },
              { label: "CI/CD", value: "GitHub Actions" },
            ].map((item) => (
              <div key={item.label} className="flex items-center justify-between text-xs">
                <span className="text-muted-foreground">{item.label}</span>
                <span className="font-mono">{item.value}</span>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Module Grid */}
      <div>
        <h2 className="text-lg font-semibold flex items-center gap-2 mb-4">
          <Shield className="h-5 w-5 text-primary" />
          Security Modules
        </h2>
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-3">
          {MODULES.map(({ name, path, icon: Icon, color, bg, desc }) => (
            <Link
              key={path}
              to={path}
              className="group rounded-lg border border-border bg-card p-4 hover:border-primary/40 hover:shadow-sm transition-all"
            >
              <div className="flex items-center gap-3 mb-2">
                <div className={`rounded-md p-2 ${bg}`}>
                  <Icon className={`h-4 w-4 ${color}`} />
                </div>
                <span className="font-medium text-sm group-hover:text-primary transition-colors">{name}</span>
                <ArrowRight className="h-3.5 w-3.5 text-muted-foreground ml-auto opacity-0 group-hover:opacity-100 transition-opacity" />
              </div>
              <p className="text-xs text-muted-foreground leading-relaxed">{desc}</p>
            </Link>
          ))}
        </div>
      </div>
    </div>
  );
}
