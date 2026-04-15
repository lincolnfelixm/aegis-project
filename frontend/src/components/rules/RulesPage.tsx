import { useState } from "react";
import { FileCode, Sparkles, Loader2, Copy, Check, Save } from "lucide-react";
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

export default function RulesPage() {
  const [description, setDescription] = useState("");
  const [activeFormat, setActiveFormat] = useState<string>("sigma");
  const [selectedFormats, setSelectedFormats] = useState<string[]>(["sigma", "kql", "spl"]);
  const [loading, setLoading] = useState(false);
  const [rule, setRule] = useState<DetectionRule | null>(null);
  const [error, setError] = useState<string | null>(null);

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

      {/* Rule Output */}
      {rule && (
        <div className="space-y-4">
          {/* Rule metadata */}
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
            <button className="flex items-center gap-1.5 px-3 py-1.5 text-xs border border-border rounded hover:bg-accent transition-colors">
              <Save className="h-3.5 w-3.5" /> Save to Library
            </button>
          </div>

          {/* Format Tabs + Code */}
          <div className="rounded-lg border border-border bg-card">
            <div className="flex border-b border-border overflow-x-auto">
              {/* Always show Sigma + any generated conversions */}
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

      {/* Empty state */}
      {!rule && !loading && !error && (
        <div className="rounded-lg border border-border bg-card">
          <div className="p-6 flex flex-col items-center justify-center h-48 text-muted-foreground">
            <FileCode className="h-10 w-10 mb-3 opacity-30" />
            <p className="text-sm">Describe a threat and generate detection rules in multiple formats</p>
          </div>
        </div>
      )}
    </div>
  );
}
