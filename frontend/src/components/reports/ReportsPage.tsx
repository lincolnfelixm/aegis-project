import { useState, useEffect } from "react";
import { FileBarChart, Sparkles, Loader2, Copy, Check, ChevronDown, ChevronRight } from "lucide-react";
import { reportsApi } from "@/lib/api";
import type { ReportResponse, ReportTemplate, ReportSection } from "@/types";

const SAMPLE_DATA: Record<string, Record<string, unknown>> = {
  incident_report: {
    incident_id: "INC-2025-0042",
    severity: "P1",
    detected_at: "2025-01-15T14:25:00Z",
    resolved_at: "2025-01-15T18:30:00Z",
    affected_systems: ["DC01", "FS02", "WS-HR-015"],
    attack_vector: "Spear-phishing email with macro-enabled Word document",
    iocs: ["185.220.101.34", "d41d8cd98f00b204e9800998ecf8427e", "evil-domain.com"],
    mitre_techniques: ["T1566.001", "T1059.001", "T1071.001"],
    analyst: "jdoe",
    summary: "Targeted spear-phishing attack delivering Cobalt Strike beacon via macro-enabled document. Initial access through HR department, lateral movement to domain controller detected.",
    timeline: [
      { time: "14:25", event: "Phishing email delivered to HR inbox" },
      { time: "14:32", event: "Macro executed, PowerShell payload triggered" },
      { time: "14:45", event: "C2 beacon established to 185.220.101.34" },
      { time: "15:10", event: "Lateral movement to DC01 via PsExec" },
      { time: "15:30", event: "EDR alert triggered, SOC notified" },
      { time: "16:00", event: "Containment initiated — affected hosts isolated" },
    ],
  },
  executive_summary: {
    incident_id: "INC-2025-0042",
    severity: "Critical",
    business_impact: "3 systems compromised including domain controller. No confirmed data exfiltration. 4-hour production disruption.",
    response_time: "65 minutes from detection to containment",
    root_cause: "Spear-phishing email targeting HR department",
    recommendations: ["Deploy email sandboxing", "Enable macro blocking policy", "Conduct phishing awareness training"],
  },
};

function SectionView({ section }: { section: ReportSection }) {
  const [expanded, setExpanded] = useState(true);

  return (
    <div className="border-b border-border last:border-b-0">
      <button
        onClick={() => setExpanded(!expanded)}
        className="w-full px-4 py-3 text-left flex items-center gap-2 hover:bg-accent/50 transition-colors"
      >
        {expanded ? <ChevronDown className="h-4 w-4 text-muted-foreground" /> : <ChevronRight className="h-4 w-4 text-muted-foreground" />}
        <span className="font-medium text-sm">{section.heading}</span>
      </button>
      {expanded && (
        <div className="px-4 pb-4 pl-10">
          <div className="text-sm text-muted-foreground whitespace-pre-wrap leading-relaxed">
            {section.content}
          </div>
        </div>
      )}
    </div>
  );
}

export default function ReportsPage() {
  const [templates, setTemplates] = useState<ReportTemplate[]>([]);
  const [selectedTemplate, setSelectedTemplate] = useState("incident_report");
  const [title, setTitle] = useState("Incident Report — Spear Phishing Attack");
  const [dataInput, setDataInput] = useState(JSON.stringify(SAMPLE_DATA.incident_report, null, 2));
  const [loading, setLoading] = useState(false);
  const [report, setReport] = useState<ReportResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [copied, setCopied] = useState(false);

  useEffect(() => {
    reportsApi.templates().then((res: any) => {
      if (res?.templates) setTemplates(res.templates);
    }).catch(() => {});
  }, []);

  const handleTemplateChange = (templateId: string) => {
    setSelectedTemplate(templateId);
    const sample = SAMPLE_DATA[templateId];
    if (sample) {
      setDataInput(JSON.stringify(sample, null, 2));
      setTitle(templateId === "executive_summary"
        ? "Executive Summary — INC-2025-0042"
        : "Incident Report — Spear Phishing Attack"
      );
    }
  };

  const handleGenerate = async () => {
    setLoading(true);
    setError(null);
    setReport(null);

    try {
      const parsedData = JSON.parse(dataInput);
      const data = (await reportsApi.generate({
        template_type: selectedTemplate,
        data: parsedData,
        title,
      })) as ReportResponse;
      setReport(data);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Report generation failed");
    } finally {
      setLoading(false);
    }
  };

  const handleCopyMarkdown = () => {
    if (!report) return;
    navigator.clipboard.writeText(report.markdown_content);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold flex items-center gap-2">
          <FileBarChart className="h-6 w-6 text-blue-500" />
          Report Generator
        </h1>
        <p className="text-muted-foreground mt-1">
          Generate professional incident reports and executive summaries using AI
        </p>
      </div>

      {/* Input form */}
      <div className="space-y-3">
        <div className="grid grid-cols-2 gap-4">
          <div>
            <label className="text-sm font-medium mb-1.5 block">Template</label>
            <select
              value={selectedTemplate}
              onChange={(e) => handleTemplateChange(e.target.value)}
              className="w-full text-sm px-3 py-2 rounded-md border border-input bg-background focus:outline-none focus:ring-2 focus:ring-ring"
            >
              {templates.map((t) => (
                <option key={t.id} value={t.id}>{t.name}</option>
              ))}
              {templates.length === 0 && (
                <>
                  <option value="incident_report">Incident Report</option>
                  <option value="executive_summary">Executive Summary</option>
                  <option value="purple_team">Purple Team Report</option>
                  <option value="pentest">Pentest Report</option>
                </>
              )}
            </select>
          </div>
          <div>
            <label className="text-sm font-medium mb-1.5 block">Report Title</label>
            <input
              type="text"
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              className="w-full text-sm px-3 py-2 rounded-md border border-input bg-background focus:outline-none focus:ring-2 focus:ring-ring"
            />
          </div>
        </div>

        <div>
          <label className="text-sm font-medium mb-1.5 block">Incident Data (JSON)</label>
          <textarea
            value={dataInput}
            onChange={(e) => setDataInput(e.target.value)}
            className="w-full h-48 rounded-md border border-input bg-background p-4 text-sm font-mono resize-none focus:outline-none focus:ring-2 focus:ring-ring"
          />
        </div>

        <button
          onClick={handleGenerate}
          disabled={loading || !title.trim()}
          className="flex items-center gap-2 px-4 py-2 bg-primary text-primary-foreground rounded-md hover:bg-primary/90 disabled:opacity-50 transition-colors text-sm font-medium"
        >
          {loading ? <Loader2 className="h-4 w-4 animate-spin" /> : <Sparkles className="h-4 w-4" />}
          {loading ? "Generating..." : "Generate Report"}
        </button>
      </div>

      {error && (
        <div className="rounded-md border border-destructive/30 bg-destructive/5 p-3 text-sm text-destructive">
          {error}
        </div>
      )}

      {/* Report output */}
      {report && (
        <div className="space-y-4">
          {/* Header bar */}
          <div className="rounded-lg border border-border bg-card p-4 flex items-center justify-between flex-wrap gap-3">
            <div>
              <p className="font-medium text-sm">{report.title}</p>
              <div className="flex items-center gap-2 mt-1.5">
                <span className="text-xs px-2 py-0.5 rounded-full bg-secondary text-secondary-foreground">
                  {report.template_type.replace("_", " ")}
                </span>
                <span className="text-xs text-muted-foreground">
                  {report.sections.length} sections
                </span>
                {report.ai_provider && (
                  <span className="text-xs text-muted-foreground">via {report.ai_provider}</span>
                )}
              </div>
            </div>
            <button
              onClick={handleCopyMarkdown}
              className="flex items-center gap-1.5 px-3 py-1.5 text-xs border border-border rounded hover:bg-accent transition-colors"
            >
              {copied ? <Check className="h-3.5 w-3.5 text-green-500" /> : <Copy className="h-3.5 w-3.5" />}
              {copied ? "Copied!" : "Copy Markdown"}
            </button>
          </div>

          {/* Sections */}
          <div className="rounded-lg border border-border bg-card overflow-hidden">
            {report.sections.map((section, i) => (
              <SectionView key={i} section={section} />
            ))}
          </div>
        </div>
      )}

      {/* Empty state */}
      {!report && !loading && !error && (
        <div className="rounded-lg border border-border bg-card">
          <div className="p-6 flex flex-col items-center justify-center h-48 text-muted-foreground">
            <FileBarChart className="h-10 w-10 mb-3 opacity-30" />
            <p className="text-sm">Select a template and provide incident data to generate a report</p>
          </div>
        </div>
      )}
    </div>
  );
}
