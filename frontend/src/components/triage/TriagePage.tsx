import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { AlertTriangle, Play, ThumbsUp, ThumbsDown, Loader2, ChevronDown, ChevronRight, Target, Search } from "lucide-react";
import { triageApi } from "@/lib/api";
import type { TriageResult } from "@/types";

const SAMPLE_ALERT = JSON.stringify(
  {
    EventID: 4688,
    CommandLine: "powershell.exe -enc SQBuAHYAbwBrAGUALQBXAGUAYgBSAGUAcQB1AGUAcwB0AC...",
    ParentProcess: "cmd.exe",
    User: "CORP\\\\jdoe",
    Hostname: "WS-FIN-042",
    SourceIP: "10.10.5.42",
    DestinationIP: "185.220.101.34",
    DestinationPort: 443,
    ProcessId: 7832,
    ParentProcessId: 4120,
  },
  null,
  2
);

function SeverityBadge({ severity }: { severity: string }) {
  const colors: Record<string, string> = {
    P1: "bg-red-500/10 text-red-500 border-red-500/30",
    P2: "bg-orange-500/10 text-orange-500 border-orange-500/30",
    P3: "bg-yellow-500/10 text-yellow-500 border-yellow-500/30",
    P4: "bg-green-500/10 text-green-500 border-green-500/30",
  };
  return (
    <span className={`px-2.5 py-1 rounded-md text-sm font-bold border ${colors[severity] || colors.P3}`}>
      {severity}
    </span>
  );
}

function CollapsibleSection({ title, children, defaultOpen = true }: { title: string; children: React.ReactNode; defaultOpen?: boolean }) {
  const [open, setOpen] = useState(defaultOpen);
  return (
    <div className="border border-border rounded-md">
      <button
        onClick={() => setOpen(!open)}
        className="flex items-center gap-2 w-full px-4 py-3 text-sm font-medium hover:bg-accent/50 transition-colors"
      >
        {open ? <ChevronDown className="h-4 w-4" /> : <ChevronRight className="h-4 w-4" />}
        {title}
      </button>
      {open && <div className="px-4 pb-4 text-sm">{children}</div>}
    </div>
  );
}

export default function TriagePage() {
  const navigate = useNavigate();
  const [alertJson, setAlertJson] = useState(SAMPLE_ALERT);
  const [result, setResult] = useState<TriageResult | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [selectedIocs, setSelectedIocs] = useState<Set<string>>(new Set());

  const toggleIoc = (ioc: string) => {
    setSelectedIocs((prev) => {
      const next = new Set(prev);
      if (next.has(ioc)) next.delete(ioc);
      else next.add(ioc);
      return next;
    });
  };

  const handleTriage = async () => {
    setLoading(true);
    setError(null);
    setResult(null);
    setSelectedIocs(new Set());

    try {
      const parsed = JSON.parse(alertJson);
      const rawData = Array.isArray(parsed) ? (parsed.length === 1 ? parsed[0] : { events: parsed }) : parsed;
      const data = await triageApi.createAndTriage({
        raw_data: rawData,
        source: rawData.source || rawData.pname || "manual",
        title: rawData.title || rawData.processName || "Manual Alert Submission",
      }) as TriageResult;
      setResult(data);
    } catch (e) {
      if (e instanceof SyntaxError) {
        setError("Invalid JSON. Please check your alert data.");
      } else {
        setError(e instanceof Error ? e.message : "Triage failed");
      }
    } finally {
      setLoading(false);
    }
  };

  const handleFeedback = async (feedback: "agree" | "disagree") => {
    if (!result) return;
    try {
      await triageApi.submitFeedback(result.id, feedback);
      setResult({ ...result, analyst_feedback: feedback });
    } catch {
      // Silently fail — non-critical
    }
  };

  const r = result?.result;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold flex items-center gap-2">
          <AlertTriangle className="h-6 w-6 text-orange-500" />
          Alert Triage
        </h1>
        <p className="text-muted-foreground mt-1">
          Submit a security alert for AI-powered analysis, IoC extraction, and MITRE mapping
        </p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Input Panel */}
        <div className="space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="text-sm font-medium">Alert JSON</h2>
            <button onClick={() => setAlertJson(SAMPLE_ALERT)} className="text-xs text-primary hover:underline">
              Load sample
            </button>
          </div>
          <textarea
            value={alertJson}
            onChange={(e) => setAlertJson(e.target.value)}
            className="w-full h-80 rounded-md border border-input bg-background p-4 font-mono text-sm resize-none focus:outline-none focus:ring-2 focus:ring-ring"
            placeholder="Paste alert JSON here..."
          />
          <button
            onClick={handleTriage}
            disabled={loading}
            className="flex items-center gap-2 px-4 py-2 bg-primary text-primary-foreground rounded-md hover:bg-primary/90 disabled:opacity-50 transition-colors text-sm font-medium"
          >
            {loading ? <Loader2 className="h-4 w-4 animate-spin" /> : <Play className="h-4 w-4" />}
            {loading ? "Analyzing..." : "Run Triage"}
          </button>
          {error && (
            <div className="rounded-md border border-destructive/30 bg-destructive/5 p-3 text-sm text-destructive">
              {error}
            </div>
          )}
        </div>

        {/* Result Panel */}
        <div className="space-y-4">
          {!r && !loading && (
            <div className="rounded-lg border border-border bg-card p-6 flex flex-col items-center justify-center h-80 text-muted-foreground">
              <AlertTriangle className="h-10 w-10 mb-3 opacity-30" />
              <p className="text-sm">Submit an alert to see AI analysis</p>
            </div>
          )}

          {loading && (
            <div className="rounded-lg border border-border bg-card p-6 flex flex-col items-center justify-center h-80">
              <Loader2 className="h-8 w-8 animate-spin text-primary mb-3" />
              <p className="text-sm text-muted-foreground">AI is analyzing your alert...</p>
              <p className="text-xs text-muted-foreground mt-1">Provider: {result?.ai_provider || "routing..."}</p>
            </div>
          )}

          {r && (
            <div className="space-y-3">
              {/* Header: severity + risk + verdict */}
              <div className="rounded-lg border border-border bg-card p-4 flex items-center justify-between flex-wrap gap-3">
                <div className="flex items-center gap-3">
                  <SeverityBadge severity={r.severity} />
                  <div>
                    <p className="font-medium text-sm">{r.decisao}</p>
                    <p className="text-xs text-muted-foreground">
                      via {result?.ai_provider} ({result?.model_used})
                    </p>
                  </div>
                </div>
                <div className="flex flex-col items-center">
                  <span className="text-2xl font-bold">{r.risk_score}</span>
                  <span className="text-xs text-muted-foreground">Risk Score</span>
                </div>
              </div>

              <CollapsibleSection title="Technical Analysis">
                <p className="text-muted-foreground whitespace-pre-wrap">{r.analise_tecnica}</p>
              </CollapsibleSection>

              <CollapsibleSection title="5W2H Analysis" defaultOpen={false}>
                <div className="grid grid-cols-2 gap-2">
                  {Object.entries(r.five_w2h).map(([key, value]) => (
                    <div key={key} className="p-2 rounded bg-accent/30">
                      <span className="text-xs font-medium uppercase text-muted-foreground">{key.replace("_", " ")}</span>
                      <p className="text-xs mt-0.5">{value || "—"}</p>
                    </div>
                  ))}
                </div>
              </CollapsibleSection>

              {r.iocs.length > 0 && (
                <CollapsibleSection title={`Extracted IoCs (${r.iocs.length})`}>
                  <p className="text-xs text-muted-foreground mb-2">Click to select, then send to IoC Enrichment</p>
                  <div className="flex flex-wrap gap-2">
                    {r.iocs.map((ioc, i) => {
                      const selected = selectedIocs.has(ioc);
                      return (
                        <button
                          key={i}
                          onClick={() => toggleIoc(ioc)}
                          className={`px-2 py-1 rounded text-xs font-mono border transition-colors ${
                            selected
                              ? "bg-green-500/10 text-green-500 border-green-500/30"
                              : "bg-secondary border-transparent hover:border-border"
                          }`}
                        >
                          {selected && <span className="mr-1">&#10003;</span>}
                          {ioc}
                        </button>
                      );
                    })}
                  </div>
                </CollapsibleSection>
              )}

              {r.mitre_mapping.length > 0 && (
                <CollapsibleSection title={`MITRE ATT&CK (${r.mitre_mapping.length})`}>
                  <div className="space-y-2">
                    {r.mitre_mapping.map((m, i) => (
                      <div key={i} className="flex items-center justify-between p-2 rounded bg-accent/30">
                        <div className="flex items-center gap-2">
                          <Target className="h-3.5 w-3.5 text-primary" />
                          <span className="font-mono text-xs">{m.technique}</span>
                          <span className="text-xs text-muted-foreground">{m.name}</span>
                        </div>
                        <span className="text-xs font-mono">{Math.round(m.confidence * 100)}%</span>
                      </div>
                    ))}
                  </div>
                </CollapsibleSection>
              )}

              <CollapsibleSection title="Action Plan" defaultOpen={false}>
                <div className="space-y-2">
                  {[
                    { tier: "N1 — SOC Analyst", text: r.plano_acao.n1 },
                    { tier: "N2 — Incident Responder", text: r.plano_acao.n2 },
                    { tier: "N3 — Engineering / Threat Hunt", text: r.plano_acao.n3 },
                  ].map(({ tier, text }) => (
                    <div key={tier} className="p-2 rounded bg-accent/30">
                      <span className="text-xs font-medium text-primary">{tier}</span>
                      <p className="text-xs mt-0.5 text-muted-foreground">{text || "—"}</p>
                    </div>
                  ))}
                </div>
              </CollapsibleSection>

              {/* Feedback */}
              <div className="flex items-center gap-3 pt-2">
                <span className="text-xs text-muted-foreground">Analyst feedback:</span>
                <button
                  onClick={() => handleFeedback("agree")}
                  className={`flex items-center gap-1 px-3 py-1.5 rounded text-xs border transition-colors ${
                    result?.analyst_feedback === "agree" ? "bg-green-500/10 border-green-500/30 text-green-500" : "border-border hover:bg-accent"
                  }`}
                >
                  <ThumbsUp className="h-3 w-3" /> Agree
                </button>
                <button
                  onClick={() => handleFeedback("disagree")}
                  className={`flex items-center gap-1 px-3 py-1.5 rounded text-xs border transition-colors ${
                    result?.analyst_feedback === "disagree" ? "bg-red-500/10 border-red-500/30 text-red-500" : "border-border hover:bg-accent"
                  }`}
                >
                  <ThumbsDown className="h-3 w-3" /> Disagree
                </button>
              </div>
            </div>
          )}
        </div>
      </div>

      {/* Floating IoC selection bar */}
      {selectedIocs.size > 0 && (
        <div className="fixed bottom-6 left-1/2 -translate-x-1/2 z-50 flex items-center gap-3 px-4 py-3 rounded-lg border border-border bg-card shadow-lg">
          <span className="text-sm font-medium">
            {selectedIocs.size} IoC{selectedIocs.size > 1 ? "s" : ""} selected
          </span>
          <button
            onClick={() => setSelectedIocs(new Set())}
            className="text-xs text-muted-foreground hover:text-foreground transition-colors"
          >
            Clear
          </button>
          <button
            onClick={() => navigate("/ioc", { state: { iocs: Array.from(selectedIocs) } })}
            className="flex items-center gap-1.5 px-3 py-1.5 bg-primary text-primary-foreground rounded-md hover:bg-primary/90 text-sm font-medium transition-colors"
          >
            <Search className="h-3.5 w-3.5" />
            Send to IoC Enrichment
          </button>
        </div>
      )}
    </div>
  );
}
