import { useState } from "react";
import { Gauge, Loader2, AlertTriangle, ArrowUpRight } from "lucide-react";
import { severityApi } from "@/lib/api";
import type { SeverityResponse } from "@/types";

const SEVERITY_COLORS: Record<string, { bg: string; text: string; ring: string }> = {
  P1: { bg: "bg-red-500", text: "text-red-500", ring: "ring-red-500" },
  P2: { bg: "bg-orange-500", text: "text-orange-500", ring: "ring-orange-500" },
  P3: { bg: "bg-yellow-500", text: "text-yellow-500", ring: "ring-yellow-500" },
  P4: { bg: "bg-green-500", text: "text-green-500", ring: "ring-green-500" },
};

function ScoreGauge({ score, severity }: { score: number; severity: string }) {
  const colors = SEVERITY_COLORS[severity] || SEVERITY_COLORS.P4;
  const circumference = 2 * Math.PI * 54;
  const offset = circumference - (score / 100) * circumference;

  return (
    <div className="flex flex-col items-center">
      <div className="relative w-36 h-36">
        <svg className="w-full h-full -rotate-90" viewBox="0 0 120 120">
          <circle cx="60" cy="60" r="54" fill="none" stroke="currentColor" strokeWidth="8" className="text-secondary" />
          <circle
            cx="60" cy="60" r="54" fill="none" strokeWidth="8"
            stroke="currentColor"
            className={colors.text}
            strokeDasharray={circumference}
            strokeDashoffset={offset}
            strokeLinecap="round"
            style={{ transition: "stroke-dashoffset 0.5s ease" }}
          />
        </svg>
        <div className="absolute inset-0 flex flex-col items-center justify-center">
          <span className="text-3xl font-bold">{score}</span>
          <span className="text-xs text-muted-foreground">/ 100</span>
        </div>
      </div>
      <div className={`mt-3 px-4 py-1.5 rounded-full text-white font-bold text-sm ${colors.bg}`}>
        {severity}
      </div>
    </div>
  );
}

function FactorBar({ label, value, maxValue, score }: { label: string; value: string; maxValue: number; score: number }) {
  const pct = maxValue > 0 ? (score / maxValue) * 100 : 0;
  return (
    <div className="space-y-1">
      <div className="flex items-center justify-between text-sm">
        <span className="text-muted-foreground">{label}</span>
        <span className="font-mono text-xs">{value} ({score}pts)</span>
      </div>
      <div className="h-2 bg-secondary rounded-full overflow-hidden">
        <div
          className="h-full bg-primary rounded-full transition-all"
          style={{ width: `${Math.min(pct, 100)}%` }}
        />
      </div>
    </div>
  );
}

export default function SeverityPage() {
  const [formData, setFormData] = useState({
    alert_source: "EDR",
    alert_type: "Suspicious Process Execution",
    affected_assets: "WS-HR-015, DC01",
    asset_criticality: "high",
    data_sensitivity: "confidential",
    user_context: "HR Department",
    time_of_day: "off_hours",
  });
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState<SeverityResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  const handleClassify = async () => {
    setLoading(true);
    setError(null);
    setResult(null);

    try {
      const assets = formData.affected_assets
        .split(",")
        .map((a) => a.trim())
        .filter(Boolean);
      const data = (await severityApi.classify({
        alert_source: formData.alert_source,
        alert_type: formData.alert_type,
        affected_assets: assets,
        asset_criticality: formData.asset_criticality,
        data_sensitivity: formData.data_sensitivity,
        user_context: formData.user_context || undefined,
        time_of_day: formData.time_of_day || undefined,
      })) as SeverityResponse;
      setResult(data);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Classification failed");
    } finally {
      setLoading(false);
    }
  };

  const updateField = (field: string, value: string) => {
    setFormData((prev) => ({ ...prev, [field]: value }));
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold flex items-center gap-2">
          <Gauge className="h-6 w-6 text-orange-500" />
          Severity Classifier
        </h1>
        <p className="text-muted-foreground mt-1">
          Weighted severity scoring with SLA calculation and escalation path routing
        </p>
      </div>

      <div className="grid grid-cols-3 gap-6">
        {/* Input form */}
        <div className="col-span-2 space-y-4">
          <div className="rounded-lg border border-border bg-card p-5 space-y-4">
            <h3 className="text-sm font-medium">Alert Details</h3>

            <div className="grid grid-cols-2 gap-4">
              <div>
                <label className="text-xs text-muted-foreground mb-1 block">Alert Source</label>
                <input
                  type="text"
                  value={formData.alert_source}
                  onChange={(e) => updateField("alert_source", e.target.value)}
                  className="w-full text-sm px-3 py-2 rounded-md border border-input bg-background focus:outline-none focus:ring-2 focus:ring-ring"
                />
              </div>
              <div>
                <label className="text-xs text-muted-foreground mb-1 block">Alert Type</label>
                <input
                  type="text"
                  value={formData.alert_type}
                  onChange={(e) => updateField("alert_type", e.target.value)}
                  className="w-full text-sm px-3 py-2 rounded-md border border-input bg-background focus:outline-none focus:ring-2 focus:ring-ring"
                />
              </div>
            </div>

            <div>
              <label className="text-xs text-muted-foreground mb-1 block">Affected Assets (comma-separated)</label>
              <input
                type="text"
                value={formData.affected_assets}
                onChange={(e) => updateField("affected_assets", e.target.value)}
                className="w-full text-sm px-3 py-2 rounded-md border border-input bg-background focus:outline-none focus:ring-2 focus:ring-ring"
              />
            </div>

            <div className="grid grid-cols-3 gap-4">
              <div>
                <label className="text-xs text-muted-foreground mb-1 block">Asset Criticality</label>
                <select
                  value={formData.asset_criticality}
                  onChange={(e) => updateField("asset_criticality", e.target.value)}
                  className="w-full text-sm px-3 py-2 rounded-md border border-input bg-background focus:outline-none focus:ring-2 focus:ring-ring"
                >
                  <option value="low">Low</option>
                  <option value="medium">Medium</option>
                  <option value="high">High</option>
                  <option value="critical">Critical</option>
                </select>
              </div>
              <div>
                <label className="text-xs text-muted-foreground mb-1 block">Data Sensitivity</label>
                <select
                  value={formData.data_sensitivity}
                  onChange={(e) => updateField("data_sensitivity", e.target.value)}
                  className="w-full text-sm px-3 py-2 rounded-md border border-input bg-background focus:outline-none focus:ring-2 focus:ring-ring"
                >
                  <option value="public">Public</option>
                  <option value="internal">Internal</option>
                  <option value="confidential">Confidential</option>
                  <option value="restricted">Restricted</option>
                </select>
              </div>
              <div>
                <label className="text-xs text-muted-foreground mb-1 block">Time of Day</label>
                <select
                  value={formData.time_of_day}
                  onChange={(e) => updateField("time_of_day", e.target.value)}
                  className="w-full text-sm px-3 py-2 rounded-md border border-input bg-background focus:outline-none focus:ring-2 focus:ring-ring"
                >
                  <option value="business_hours">Business Hours</option>
                  <option value="off_hours">Off Hours</option>
                  <option value="weekend">Weekend</option>
                </select>
              </div>
            </div>

            <div>
              <label className="text-xs text-muted-foreground mb-1 block">User Context (optional)</label>
              <input
                type="text"
                value={formData.user_context}
                onChange={(e) => updateField("user_context", e.target.value)}
                placeholder="e.g., Executive, IT Admin, Contractor..."
                className="w-full text-sm px-3 py-2 rounded-md border border-input bg-background focus:outline-none focus:ring-2 focus:ring-ring"
              />
            </div>

            <button
              onClick={handleClassify}
              disabled={loading}
              className="flex items-center gap-2 px-4 py-2 bg-primary text-primary-foreground rounded-md hover:bg-primary/90 disabled:opacity-50 transition-colors text-sm font-medium"
            >
              {loading ? <Loader2 className="h-4 w-4 animate-spin" /> : <Gauge className="h-4 w-4" />}
              {loading ? "Classifying..." : "Classify Severity"}
            </button>
          </div>

          {error && (
            <div className="rounded-md border border-destructive/30 bg-destructive/5 p-3 text-sm text-destructive">
              {error}
            </div>
          )}

          {/* Factor breakdown */}
          {result && (
            <div className="rounded-lg border border-border bg-card p-5 space-y-4">
              <h3 className="text-sm font-medium">Scoring Breakdown</h3>
              <FactorBar
                label="Asset Criticality (35%)"
                value={result.factors.asset_criticality?.value || ""}
                maxValue={35}
                score={result.factors.asset_criticality?.weighted_score || 0}
              />
              <FactorBar
                label="Data Sensitivity (25%)"
                value={result.factors.data_sensitivity?.value || ""}
                maxValue={25}
                score={result.factors.data_sensitivity?.weighted_score || 0}
              />
              <FactorBar
                label="Time Context (15%)"
                value={result.factors.time_of_day?.value || ""}
                maxValue={15}
                score={result.factors.time_of_day?.weighted_score || 0}
              />
              <FactorBar
                label="Affected Assets (25%)"
                value={`${result.factors.affected_assets?.count || 0} asset(s)`}
                maxValue={25}
                score={result.factors.affected_assets?.weighted_score || 0}
              />
            </div>
          )}
        </div>

        {/* Result panel */}
        <div className="space-y-4">
          {result ? (
            <>
              <div className="rounded-lg border border-border bg-card p-5 flex flex-col items-center">
                <ScoreGauge score={result.score} severity={result.severity} />
              </div>

              <div className="rounded-lg border border-border bg-card p-4 space-y-3">
                <div className="flex items-center gap-2">
                  <AlertTriangle className="h-4 w-4 text-muted-foreground" />
                  <span className="text-sm font-medium">Response SLA</span>
                </div>
                <p className="text-2xl font-bold">
                  {result.sla_hours}h
                </p>
                <p className="text-xs text-muted-foreground">{result.justification}</p>
              </div>

              <div className="rounded-lg border border-border bg-card p-4 space-y-3">
                <div className="flex items-center gap-2">
                  <ArrowUpRight className="h-4 w-4 text-muted-foreground" />
                  <span className="text-sm font-medium">Escalation Path</span>
                </div>
                <div className="space-y-1.5">
                  {result.escalation_path.split("→").map((step, i) => (
                    <div key={i} className="flex items-center gap-2">
                      <div className={`w-2 h-2 rounded-full ${i === 0 ? "bg-primary" : "bg-secondary"}`} />
                      <span className="text-sm">{step.trim()}</span>
                    </div>
                  ))}
                </div>
              </div>
            </>
          ) : (
            <div className="rounded-lg border border-border bg-card p-6 flex flex-col items-center justify-center h-64 text-muted-foreground">
              <Gauge className="h-10 w-10 mb-3 opacity-30" />
              <p className="text-sm text-center">Fill in alert details and classify to see severity score</p>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
