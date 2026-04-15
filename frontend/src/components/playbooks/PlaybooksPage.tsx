import { useState, useEffect } from "react";
import { BookOpen, Sparkles, Loader2, Copy, Check } from "lucide-react";
import { playbooksApi } from "@/lib/api";
import type { PlaybookResponse, PlaybookTemplate } from "@/types";

const CATEGORY_ICONS: Record<string, string> = {
  phishing: "🎣",
  malware: "🦠",
  credential_leak: "🔑",
  ransomware: "💀",
  insider_threat: "👤",
};

function MarkdownRenderer({ content }: { content: string }) {
  // Simple markdown renderer for playbook content
  const lines = content.split("\n");

  return (
    <div className="prose-sm max-w-none">
      {lines.map((line, i) => {
        if (line.startsWith("# ")) {
          return <h2 key={i} className="text-lg font-bold mt-6 mb-2 first:mt-0">{line.slice(2)}</h2>;
        }
        if (line.startsWith("## ")) {
          return <h3 key={i} className="text-base font-semibold mt-5 mb-2">{line.slice(3)}</h3>;
        }
        if (line.startsWith("### ")) {
          return <h4 key={i} className="text-sm font-semibold mt-4 mb-1">{line.slice(4)}</h4>;
        }
        if (line.startsWith("- ") || line.startsWith("* ")) {
          return (
            <div key={i} className="flex items-start gap-2 ml-4 my-0.5">
              <span className="text-muted-foreground mt-1.5">•</span>
              <span className="text-sm text-muted-foreground">{line.slice(2)}</span>
            </div>
          );
        }
        if (/^\d+\.\s/.test(line)) {
          const match = line.match(/^(\d+)\.\s(.+)/);
          if (match) {
            return (
              <div key={i} className="flex items-start gap-2 ml-4 my-0.5">
                <span className="text-xs font-mono text-primary font-bold mt-0.5 w-5">{match[1]}.</span>
                <span className="text-sm text-muted-foreground">{match[2]}</span>
              </div>
            );
          }
        }
        if (line.startsWith("**") && line.endsWith("**")) {
          return <p key={i} className="text-sm font-semibold mt-2">{line.replace(/\*\*/g, "")}</p>;
        }
        if (line.trim() === "") {
          return <div key={i} className="h-2" />;
        }
        return <p key={i} className="text-sm text-muted-foreground leading-relaxed">{line}</p>;
      })}
    </div>
  );
}

export default function PlaybooksPage() {
  const [templates, setTemplates] = useState<PlaybookTemplate[]>([]);
  const [title, setTitle] = useState("Phishing Incident Response Playbook");
  const [category, setCategory] = useState("phishing");
  const [description, setDescription] = useState("");
  const [loading, setLoading] = useState(false);
  const [playbook, setPlaybook] = useState<PlaybookResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [copied, setCopied] = useState(false);

  useEffect(() => {
    playbooksApi.templates().then((res: any) => {
      if (res?.templates) setTemplates(res.templates);
    }).catch(() => {});
  }, []);

  const handleGenerate = async () => {
    if (!description.trim()) return;
    setLoading(true);
    setError(null);
    setPlaybook(null);

    try {
      const data = (await playbooksApi.generate({
        title: title.trim(),
        category: category || undefined,
        description: description.trim(),
      })) as PlaybookResponse;
      setPlaybook(data);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Playbook generation failed");
    } finally {
      setLoading(false);
    }
  };

  const handleCopy = () => {
    if (!playbook) return;
    navigator.clipboard.writeText(playbook.markdown_content);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold flex items-center gap-2">
          <BookOpen className="h-6 w-6 text-amber-500" />
          Playbook Builder
        </h1>
        <p className="text-muted-foreground mt-1">
          Generate incident response playbooks with escalation paths and CACAO-structured steps
        </p>
      </div>

      {/* Template cards */}
      <div className="grid grid-cols-5 gap-3">
        {(templates.length > 0 ? templates : [
          { id: "phishing", name: "Phishing", description: "Email phishing investigation" },
          { id: "malware", name: "Malware", description: "Malware containment" },
          { id: "credential_leak", name: "Credential Leak", description: "Credential response" },
          { id: "ransomware", name: "Ransomware", description: "Ransomware recovery" },
          { id: "insider_threat", name: "Insider Threat", description: "Insider investigation" },
        ]).map((t) => (
          <button
            key={t.id}
            onClick={() => {
              setCategory(t.id);
              setTitle(`${t.name} Incident Response Playbook`);
            }}
            className={`rounded-lg border p-3 text-left transition-colors ${
              category === t.id
                ? "border-primary bg-primary/5"
                : "border-border bg-card hover:bg-accent/50"
            }`}
          >
            <span className="text-lg">{CATEGORY_ICONS[t.id] || "📋"}</span>
            <p className="text-xs font-medium mt-1">{t.name}</p>
          </button>
        ))}
      </div>

      {/* Input form */}
      <div className="space-y-3">
        <div>
          <label className="text-sm font-medium mb-1.5 block">Playbook Title</label>
          <input
            type="text"
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            className="w-full text-sm px-3 py-2 rounded-md border border-input bg-background focus:outline-none focus:ring-2 focus:ring-ring"
          />
        </div>

        <div>
          <label className="text-sm font-medium mb-1.5 block">Scenario Description</label>
          <textarea
            value={description}
            onChange={(e) => setDescription(e.target.value)}
            placeholder={`Describe the incident scenario for playbook generation, e.g.:\n\n"Employee received a targeted spear-phishing email with a macro-enabled Word attachment. The macro executed PowerShell that downloaded a second-stage payload. EDR detected lateral movement to the domain controller."`}
            className="w-full h-32 rounded-md border border-input bg-background p-4 text-sm resize-none focus:outline-none focus:ring-2 focus:ring-ring"
          />
        </div>

        <button
          onClick={handleGenerate}
          disabled={loading || !description.trim()}
          className="flex items-center gap-2 px-4 py-2 bg-primary text-primary-foreground rounded-md hover:bg-primary/90 disabled:opacity-50 transition-colors text-sm font-medium"
        >
          {loading ? <Loader2 className="h-4 w-4 animate-spin" /> : <Sparkles className="h-4 w-4" />}
          {loading ? "Generating..." : "Generate Playbook"}
        </button>
      </div>

      {error && (
        <div className="rounded-md border border-destructive/30 bg-destructive/5 p-3 text-sm text-destructive">
          {error}
        </div>
      )}

      {/* Playbook output */}
      {playbook && (
        <div className="space-y-4">
          <div className="rounded-lg border border-border bg-card p-4 flex items-center justify-between flex-wrap gap-3">
            <div>
              <p className="font-medium text-sm">{playbook.title}</p>
              <div className="flex items-center gap-2 mt-1.5">
                {playbook.category && (
                  <span className="text-xs px-2 py-0.5 rounded-full bg-secondary text-secondary-foreground">
                    {CATEGORY_ICONS[playbook.category] || ""} {playbook.category.replace("_", " ")}
                  </span>
                )}
                {playbook.ai_provider && (
                  <span className="text-xs text-muted-foreground">via {playbook.ai_provider}</span>
                )}
              </div>
            </div>
            <button
              onClick={handleCopy}
              className="flex items-center gap-1.5 px-3 py-1.5 text-xs border border-border rounded hover:bg-accent transition-colors"
            >
              {copied ? <Check className="h-3.5 w-3.5 text-green-500" /> : <Copy className="h-3.5 w-3.5" />}
              {copied ? "Copied!" : "Copy Markdown"}
            </button>
          </div>

          <div className="rounded-lg border border-border bg-card p-6">
            <MarkdownRenderer content={playbook.markdown_content} />
          </div>
        </div>
      )}

      {/* Empty state */}
      {!playbook && !loading && !error && (
        <div className="rounded-lg border border-border bg-card">
          <div className="p-6 flex flex-col items-center justify-center h-48 text-muted-foreground">
            <BookOpen className="h-10 w-10 mb-3 opacity-30" />
            <p className="text-sm">Select a category and describe the scenario to generate an IR playbook</p>
          </div>
        </div>
      )}
    </div>
  );
}
