import { useState, useEffect } from "react";
import { FileCode, Sparkles, Loader2, Copy, Check, Save, CheckCircle, Library, ChevronDown, ChevronRight, Trash2 } from "lucide-react";
import { rulesApi } from "@/lib/api";
import type { DetectionRule } from "@/types";

const FORMATS = ["sigma", "yara_l", "kql", "spl", "eql"] as const;
const FORMAT_LABELS: Record<string, string> = {
  sigma: "Sigma",
  yara_l: "YARA-L 2.0",
  kql: "KQL",
  spl: "SPL",
  eql: "EQL",
};

const SEVERITY_COLORS: Record<string, string> = {
  critical: "bg-red-500/10 text-red-500",
  high: "bg-orange-500/10 text-orange-500",
  medium: "bg-yellow-500/10 text-yellow-500",
  low: "bg-green-500/10 text-green-500",
  informational: "bg-blue-500/10 text-blue-500",
};

function CodeBlock({ code, language: _language }: { code: string; language: string }) {
  const [copied, setCopied] = useState(false);

  const handleCopy = () => {
    navigator.clipboard.writeText(code);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  return (
    <div className="relative">
      <button
        onClick={handleCopy}
        className="absolute top-3 right-3 p-1.5 rounded hover:bg-accent transition-colors"
        title="Copy to clipboard"
      >
        {copied ? <Check className="h-4 w-4 text-green-500" /> : <Copy className="h-4 w-4 text-muted-foreground" />}
      </button>
      <pre className="bg-background rounded-md p-4 overflow-x-auto text-sm font-mono leading-relaxed border border-border">
        <code>{code}</code>
      </pre>
    </div>
  );
}

function RuleViewer({ rule }: { rule: DetectionRule }) {
  const [activeFormat, setActiveFormat] = useState<string>("sigma");

  const getCodeForFormat = (fmt: string): string => {
    if (fmt === "sigma") return rule.sigma_yaml || "# No Sigma rule generated";
    return rule.conversions?.[fmt] || `# ${FORMAT_LABELS[fmt]} conversion not available`;
  };

  const formatTabs = ["sigma", ...Object.keys(rule.conversions || {})];

  return (
    <div className="rounded-lg border border-border bg-card">
      <div className="flex border-b border-border overflow-x-auto">
        {formatTabs.map((fmt) => (
          <button
            key={fmt}
            onClick={() => setActiveFormat(fmt)}
            className={`px-4 py-2.5 text-sm font-medium transition-colors whitespace-nowrap ${
              activeFormat === fmt
                ? "text-primary border-b-2 border-primary"
                : "text-muted-foreground hover:text-foreground"
            }`}
          >
            {FORMAT_LABELS[fmt] || fmt.toUpperCase()}
          </button>
        ))}
      </div>
      <div className="p-4">
        <CodeBlock code={getCodeForFormat(activeFormat)} language={activeFormat} />
      </div>
    </div>
  );
}

export default function RulesPage() {
  const [description, setDescription] = useState("");
  const [activeFormat, setActiveFormat] = useState<string>("sigma");
  const [selectedFormats, setSelectedFormats] = useState<string[]>(["sigma", "kql", "spl"]);
  const [loading, setLoading] = useState(false);
  const [rule, setRule] = useState<DetectionRule | null>(null);
  const [error, setError] = useState<string | null>(null);

  // Library state
  const [library, setLibrary] = useState<DetectionRule[]>([]);
  const [libraryLoading, setLibraryLoading] = useState(true);
  const [expandedRuleId, setExpandedRuleId] = useState<string | null>(null);

  useEffect(() => {
    loadLibrary();
  }, []);

  const loadLibrary = async () => {
    setLibraryLoading(true);
    try {
      const data = (await rulesApi.list()) as DetectionRule[];
      setLibrary(data);
    } catch {
      // non-critical
    } finally {
      setLibraryLoading(false);
    }
  };

  const toggleFormat = (fmt: string) => {
    setSelectedFormats((prev) =>
      prev.includes(fmt) ? prev.filter((f) => f !== fmt) : [...prev, fmt]
    );
  };

  const handleGenerate = async () => {
    if (!description.trim()) return;
    setLoading(true);
    setError(null);
    setRule(null);

    try {
      const data = (await rulesApi.generate({
        description: description.trim(),
        formats: selectedFormats,
      })) as DetectionRule;
      setRule(data);
      setActiveFormat("sigma");
      // Refresh library to include the new rule
      await loadLibrary();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Rule generation failed");
    } finally {
      setLoading(false);
    }
  };

  const getCodeForFormat = (fmt: string): string => {
    if (!rule) return "";
    if (fmt === "sigma") return rule.sigma_yaml || "# No Sigma rule generated";
    return rule.conversions?.[fmt] || `# ${FORMAT_LABELS[fmt]} conversion not available`;
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold flex items-center gap-2">
          <FileCode className="h-6 w-6 text-green-500" />
          Detection Rule Generator
        </h1>
        <p className="text-muted-foreground mt-1">
          Generate Sigma, YARA-L, KQL, SPL, and EQL rules from threat descriptions using AI
        </p>
      </div>

      {/* Input */}
      <div className="space-y-3">
        <label className="text-sm font-medium">Threat Description</label>
        <textarea
          value={description}
          onChange={(e) => setDescription(e.target.value)}
          placeholder={`Describe the threat to detect, e.g.:\n\n"Detect encoded PowerShell commands executed via cmd.exe that make outbound HTTPS connections to external IPs, which may indicate command-and-control activity or living-off-the-land attacks."`}
          className="w-full h-32 rounded-md border border-input bg-background p-4 text-sm resize-none focus:outline-none focus:ring-2 focus:ring-ring"
        />

        {/* Format checkboxes */}
        <div className="flex items-center gap-4 flex-wrap">
          <span className="text-xs text-muted-foreground">Output formats:</span>
          {FORMATS.map((fmt) => (
            <label key={fmt} className="flex items-center gap-1.5 text-xs cursor-pointer">
              <input
                type="checkbox"
                checked={selectedFormats.includes(fmt)}
                onChange={() => toggleFormat(fmt)}
                className="rounded border-border"
              />
              {FORMAT_LABELS[fmt]}
            </label>
          ))}
        </div>

        <button
          onClick={handleGenerate}
          disabled={loading || !description.trim()}
          className="flex items-center gap-2 px-4 py-2 bg-primary text-primary-foreground rounded-md hover:bg-primary/90 disabled:opacity-50 transition-colors text-sm font-medium"
        >
          {loading ? <Loader2 className="h-4 w-4 animate-spin" /> : <Sparkles className="h-4 w-4" />}
          {loading ? "Generating..." : "Generate Rule"}
        </button>
      </div>

      {error && (
        <div className="rounded-md border border-destructive/30 bg-destructive/5 p-3 text-sm text-destructive">
          {error}
        </div>
      )}

      {/* Generated Rule Output */}
      {rule && (
        <div className="space-y-4">
          <div className="rounded-lg border border-border bg-card p-4 flex items-center justify-between flex-wrap gap-3">
            <div>
              <p className="font-medium text-sm">{rule.title}</p>
              <div className="flex gap-2 mt-1.5">
                {rule.severity && (
                  <span className="text-xs px-2 py-0.5 rounded-full bg-secondary text-secondary-foreground">
                    {rule.severity}
                  </span>
                )}
                {rule.mitre_techniques?.map((t) => (
                  <span key={t} className="text-xs px-2 py-0.5 rounded-full bg-primary/10 text-primary font-mono">
                    {t}
                  </span>
                ))}
              </div>
            </div>
            <span className="flex items-center gap-1.5 px-3 py-1.5 text-xs border border-green-500/30 bg-green-500/10 text-green-500 rounded">
              <CheckCircle className="h-3.5 w-3.5" /> Saved to Library
            </span>
          </div>

          <div className="rounded-lg border border-border bg-card">
            <div className="flex border-b border-border overflow-x-auto">
              {["sigma", ...Object.keys(rule.conversions || {})].map((fmt) => (
                <button
                  key={fmt}
                  onClick={() => setActiveFormat(fmt)}
                  className={`px-4 py-2.5 text-sm font-medium transition-colors whitespace-nowrap ${
                    activeFormat === fmt
                      ? "text-primary border-b-2 border-primary"
                      : "text-muted-foreground hover:text-foreground"
                  }`}
                >
                  {FORMAT_LABELS[fmt] || fmt.toUpperCase()}
                </button>
              ))}
            </div>
            <div className="p-4">
              <CodeBlock code={getCodeForFormat(activeFormat)} language={activeFormat} />
            </div>
          </div>
        </div>
      )}

      {/* Empty state (only when no rule generated and library is empty) */}
      {!rule && !loading && !error && library.length === 0 && !libraryLoading && (
        <div className="rounded-lg border border-border bg-card">
          <div className="p-6 flex flex-col items-center justify-center h-48 text-muted-foreground">
            <FileCode className="h-10 w-10 mb-3 opacity-30" />
            <p className="text-sm">Describe a threat and generate detection rules in multiple formats</p>
          </div>
        </div>
      )}

      {/* Rule Library */}
      <div className="space-y-3">
        <h2 className="text-sm font-semibold flex items-center gap-2">
          <Library className="h-4 w-4" />
          Rule Library
          {!libraryLoading && (
            <span className="text-xs font-normal text-muted-foreground">
              ({library.length} rule{library.length !== 1 ? "s" : ""})
            </span>
          )}
        </h2>

        {libraryLoading && (
          <div className="rounded-lg border border-border bg-card p-6 flex items-center justify-center">
            <Loader2 className="h-5 w-5 animate-spin text-muted-foreground" />
          </div>
        )}

        {!libraryLoading && library.length === 0 && (
          <div className="rounded-lg border border-border bg-card p-6 text-center">
            <p className="text-sm text-muted-foreground">No rules saved yet. Generate a rule above to get started.</p>
          </div>
        )}

        {!libraryLoading && library.length > 0 && (
          <div className="rounded-lg border border-border bg-card divide-y divide-border">
            {library.map((r) => {
              const isExpanded = expandedRuleId === r.id;
              const formatCount = Object.keys(r.conversions || {}).length + (r.sigma_yaml ? 1 : 0);
              return (
                <div key={r.id}>
                  <button
                    onClick={() => setExpandedRuleId(isExpanded ? null : r.id)}
                    className="w-full px-4 py-3 flex items-center gap-3 text-left hover:bg-accent/50 transition-colors"
                  >
                    {isExpanded ? (
                      <ChevronDown className="h-4 w-4 text-muted-foreground shrink-0" />
                    ) : (
                      <ChevronRight className="h-4 w-4 text-muted-foreground shrink-0" />
                    )}
                    <div className="min-w-0 flex-1">
                      <p className="text-sm font-medium truncate">{r.title}</p>
                      <p className="text-xs text-muted-foreground truncate mt-0.5">{r.description}</p>
                    </div>
                    <div className="flex items-center gap-2 shrink-0">
                      {r.severity && (
                        <span className={`text-xs px-1.5 py-0.5 rounded ${SEVERITY_COLORS[r.severity] || "bg-secondary text-secondary-foreground"}`}>
                          {r.severity}
                        </span>
                      )}
                      <span className="text-xs text-muted-foreground">
                        {formatCount} format{formatCount !== 1 ? "s" : ""}
                      </span>
                      <span className="text-xs text-muted-foreground">
                        {new Date(r.created_at).toLocaleDateString()}
                      </span>
                    </div>
                  </button>
                  {isExpanded && (
                    <div className="px-4 pb-4">
                      <div className="flex items-center justify-between mb-3">
                        <div className="flex gap-1.5">
                          {r.mitre_techniques && r.mitre_techniques.length > 0 &&
                            r.mitre_techniques.map((t) => (
                              <span key={t} className="text-xs px-2 py-0.5 rounded-full bg-primary/10 text-primary font-mono">
                                {t}
                              </span>
                            ))}
                        </div>
                        <button
                          onClick={async (e) => {
                            e.stopPropagation();
                            try {
                              await rulesApi.delete(r.id);
                              setExpandedRuleId(null);
                              if (rule?.id === r.id) setRule(null);
                              await loadLibrary();
                            } catch {}
                          }}
                          className="flex items-center gap-1 px-2 py-1 text-xs text-destructive hover:bg-destructive/10 rounded transition-colors"
                        >
                          <Trash2 className="h-3.5 w-3.5" /> Delete
                        </button>
                      </div>
                      <RuleViewer rule={r} />
                    </div>
                  )}
                </div>
              );
            })}
          </div>
        )}
      </div>
    </div>
  );
}
