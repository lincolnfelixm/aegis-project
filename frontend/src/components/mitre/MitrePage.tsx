import { useState } from "react";
import { Target, Sparkles, Loader2, ChevronDown, ChevronRight } from "lucide-react";
import { mitreApi } from "@/lib/api";
import type { MITREMapResponse, TechniqueMatch } from "@/types";

const TACTIC_COLORS: Record<string, string> = {
  "Reconnaissance": "bg-slate-500",
  "Resource Development": "bg-slate-600",
  "Initial Access": "bg-red-600",
  "Execution": "bg-red-500",
  "Persistence": "bg-orange-500",
  "Privilege Escalation": "bg-orange-600",
  "Defense Evasion": "bg-yellow-500",
  "Credential Access": "bg-yellow-600",
  "Discovery": "bg-green-500",
  "Lateral Movement": "bg-green-600",
  "Collection": "bg-blue-500",
  "Exfiltration": "bg-blue-600",
  "Command and Control": "bg-purple-500",
  "Impact": "bg-pink-600",
};

function ConfidenceBar({ value }: { value: number }) {
  const pct = Math.round(value * 100);
  const color = pct >= 80 ? "bg-red-500" : pct >= 60 ? "bg-orange-500" : pct >= 40 ? "bg-yellow-500" : "bg-green-500";
  return (
    <div className="flex items-center gap-2">
      <div className="flex-1 h-2 bg-secondary rounded-full overflow-hidden">
        <div className={`h-full ${color} rounded-full transition-all`} style={{ width: `${pct}%` }} />
      </div>
      <span className="text-xs font-mono text-muted-foreground w-10 text-right">{pct}%</span>
    </div>
  );
}

function TechniqueCard({ technique }: { technique: TechniqueMatch }) {
  const [expanded, setExpanded] = useState(false);
  const tacticColor = TACTIC_COLORS[technique.tactic] || "bg-gray-500";

  return (
    <div className="rounded-lg border border-border bg-card overflow-hidden">
      <button
        onClick={() => setExpanded(!expanded)}
        className="w-full p-4 text-left flex items-start gap-3 hover:bg-accent/50 transition-colors"
      >
        <div className="mt-0.5">
          {expanded ? <ChevronDown className="h-4 w-4 text-muted-foreground" /> : <ChevronRight className="h-4 w-4 text-muted-foreground" />}
        </div>
        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-2 flex-wrap">
            <a
              href={`https://attack.mitre.org/techniques/${technique.technique_id.replace(".", "/")}/`}
              target="_blank"
              rel="noopener noreferrer"
              onClick={(e) => e.stopPropagation()}
              className="font-mono text-xs px-2 py-0.5 rounded bg-primary/10 text-primary font-medium hover:bg-primary/20 transition-colors"
            >
              {technique.technique_id}
            </a>
            <span className={`text-xs px-2 py-0.5 rounded text-white ${tacticColor}`}>
              {technique.tactic}
            </span>
          </div>
          <p className="font-medium text-sm mt-1.5">{technique.technique_name}</p>
          <div className="mt-2 w-48">
            <ConfidenceBar value={technique.confidence} />
          </div>
        </div>
      </button>
      {expanded && technique.reasoning && (
        <div className="px-4 pb-4 pl-11 border-t border-border">
          <p className="text-sm text-muted-foreground mt-3">{technique.reasoning}</p>
        </div>
      )}
    </div>
  );
}

function TacticHeatmap({ techniques }: { techniques: TechniqueMatch[] }) {
  const byTactic = techniques.reduce<Record<string, TechniqueMatch[]>>((acc, t) => {
    (acc[t.tactic] = acc[t.tactic] || []).push(t);
    return acc;
  }, {});

  const allTactics = [
    "Reconnaissance", "Resource Development", "Initial Access", "Execution",
    "Persistence", "Privilege Escalation", "Defense Evasion", "Credential Access",
    "Discovery", "Lateral Movement", "Collection", "Exfiltration",
    "Command and Control", "Impact",
  ];

  return (
    <div className="rounded-lg border border-border bg-card p-4">
      <h3 className="text-sm font-medium mb-3">ATT&CK Kill Chain Coverage</h3>
      <div className="grid grid-cols-7 gap-1.5">
        {allTactics.map((tactic) => {
          const matched = byTactic[tactic];
          const maxConf = matched ? Math.max(...matched.map((t) => t.confidence)) : 0;
          return (
            <div
              key={tactic}
              className={`rounded p-2 text-center transition-colors ${
                matched
                  ? `${TACTIC_COLORS[tactic]} text-white`
                  : "bg-secondary text-muted-foreground"
              }`}
              style={{ opacity: matched ? 0.4 + maxConf * 0.6 : 0.3 }}
              title={matched ? `${matched.length} technique(s) matched` : "No match"}
            >
              <p className="text-[10px] leading-tight font-medium truncate">{tactic}</p>
              {matched && <p className="text-xs font-bold mt-0.5">{matched.length}</p>}
            </div>
          );
        })}
      </div>
    </div>
  );
}

export default function MitrePage() {
  const [description, setDescription] = useState("");
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState<MITREMapResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  const handleMap = async () => {
    if (!description.trim()) return;
    setLoading(true);
    setError(null);
    setResult(null);

    try {
      const data = (await mitreApi.map(description.trim())) as MITREMapResponse;
      setResult(data);
    } catch (e) {
      setError(e instanceof Error ? e.message : "MITRE mapping failed");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold flex items-center gap-2">
          <Target className="h-6 w-6 text-red-500" />
          MITRE ATT&CK Mapper
        </h1>
        <p className="text-muted-foreground mt-1">
          Map observed behaviors and alerts to MITRE ATT&CK techniques using AI
        </p>
      </div>

      {/* Input */}
      <div className="space-y-3">
        <label className="text-sm font-medium">Behavior Description</label>
        <textarea
          value={description}
          onChange={(e) => setDescription(e.target.value)}
          placeholder={`Describe the observed behavior or paste alert data, e.g.:\n\n"PowerShell process spawned from Word macro, executed encoded command that downloaded a DLL from external IP, then established a reverse shell connection using certutil for LOLBin abuse."`}
          className="w-full h-32 rounded-md border border-input bg-background p-4 text-sm resize-none focus:outline-none focus:ring-2 focus:ring-ring"
        />
        <button
          onClick={handleMap}
          disabled={loading || !description.trim()}
          className="flex items-center gap-2 px-4 py-2 bg-primary text-primary-foreground rounded-md hover:bg-primary/90 disabled:opacity-50 transition-colors text-sm font-medium"
        >
          {loading ? <Loader2 className="h-4 w-4 animate-spin" /> : <Sparkles className="h-4 w-4" />}
          {loading ? "Mapping..." : "Map to ATT&CK"}
        </button>
      </div>

      {error && (
        <div className="rounded-md border border-destructive/30 bg-destructive/5 p-3 text-sm text-destructive">
          {error}
        </div>
      )}

      {/* Results */}
      {result && (
        <div className="space-y-4">
          <div className="flex items-center justify-between">
            <p className="text-sm font-medium">
              {result.techniques.length} technique{result.techniques.length !== 1 ? "s" : ""} identified
            </p>
            {result.ai_provider && (
              <span className="text-xs text-muted-foreground">via {result.ai_provider}</span>
            )}
          </div>

          {/* Heatmap */}
          {result.techniques.length > 0 && <TacticHeatmap techniques={result.techniques} />}

          {/* Technique cards */}
          <div className="space-y-2">
            {result.techniques
              .sort((a, b) => b.confidence - a.confidence)
              .map((tech, i) => (
                <TechniqueCard key={`${tech.technique_id}-${i}`} technique={tech} />
              ))}
          </div>
        </div>
      )}

      {/* Empty state */}
      {!result && !loading && !error && (
        <div className="rounded-lg border border-border bg-card">
          <div className="p-6 flex flex-col items-center justify-center h-48 text-muted-foreground">
            <Target className="h-10 w-10 mb-3 opacity-30" />
            <p className="text-sm">Describe observed behavior to map it to MITRE ATT&CK techniques</p>
          </div>
        </div>
      )}
    </div>
  );
}
