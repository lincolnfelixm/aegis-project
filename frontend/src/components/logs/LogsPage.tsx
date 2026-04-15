import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { FileText, Sparkles, Loader2, ChevronDown, ChevronRight, AlertTriangle, Copy, Check, Search } from "lucide-react";
import { logsApi } from "@/lib/api";
import type { LogParseResponse, NormalizedEvent } from "@/types";

const SAMPLE_LOGS = {
  cef: `CEF:0|Microsoft|Windows|10.0|4688|Process Creation|5|src=10.10.5.42 dst=185.220.101.34 duser=jdoe act=ProcessCreate fname=powershell.exe
CEF:0|Fortinet|FortiGate|7.0|0419|traffic:forward|3|src=192.168.1.105 dst=91.132.56.78 dpt=443 act=blocked`,
  json: `{"timestamp":"2025-01-15T16:45:12Z","source_ip":"91.132.56.78","user":"admin","action":"login_failed","outcome":"blocked"}
{"timestamp":"2025-01-15T16:45:15Z","source_ip":"91.132.56.78","user":"admin","action":"login_failed","outcome":"blocked"}
{"timestamp":"2025-01-15T16:47:22Z","source_ip":"91.132.56.78","user":"admin","action":"login_success","outcome":"allowed"}`,
  syslog: `<14>Jan 15 14:25:00 fw-01 traffic: allow src=10.10.5.42 dst=8.8.8.8 proto=UDP dpt=53
<11>Jan 15 14:25:03 fw-01 alert: deny src=10.10.5.42 dst=185.220.101.34 proto=TCP dpt=4444
<14>Jan 15 14:25:05 web-01 access: GET /api/v1/users 200 src=172.16.0.15`,
};

const FORMAT_BADGES: Record<string, { label: string; color: string }> = {
  cef: { label: "CEF", color: "bg-blue-500" },
  json: { label: "JSON", color: "bg-green-500" },
  syslog: { label: "Syslog", color: "bg-purple-500" },
  xml: { label: "XML", color: "bg-orange-500" },
  csv: { label: "CSV", color: "bg-yellow-600" },
  leef: { label: "LEEF", color: "bg-teal-500" },
  unknown: { label: "Unknown", color: "bg-gray-500" },
};

function EventRow({ event, index, selectedIocs, onToggleIoc }: {
  event: NormalizedEvent;
  index: number;
  selectedIocs: Set<string>;
  onToggleIoc: (ioc: string) => void;
}) {
  const [expanded, setExpanded] = useState(false);
  const [copied, setCopied] = useState(false);

  const handleCopy = () => {
    navigator.clipboard.writeText(JSON.stringify(event.raw_fields, null, 2));
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  return (
    <div className="border-b border-border last:border-b-0">
      <button
        onClick={() => setExpanded(!expanded)}
        className="w-full px-4 py-3 text-left flex items-center gap-3 hover:bg-accent/50 transition-colors text-sm"
      >
        <span className="text-xs font-mono text-muted-foreground w-6">{index + 1}</span>
        {expanded ? <ChevronDown className="h-3.5 w-3.5 text-muted-foreground" /> : <ChevronRight className="h-3.5 w-3.5 text-muted-foreground" />}

        <div className="flex items-center gap-3 flex-1 min-w-0 overflow-hidden">
          {event.timestamp && (
            <span className="text-xs font-mono text-muted-foreground whitespace-nowrap">{event.timestamp}</span>
          )}
          {event.source_ip && (
            <span className="text-xs font-mono px-1.5 py-0.5 bg-secondary rounded">{event.source_ip}</span>
          )}
          {event.source_ip && event.dest_ip && (
            <span className="text-xs text-muted-foreground">→</span>
          )}
          {event.dest_ip && (
            <span className="text-xs font-mono px-1.5 py-0.5 bg-secondary rounded">{event.dest_ip}</span>
          )}
          {event.user && (
            <span className="text-xs px-1.5 py-0.5 bg-primary/10 text-primary rounded">{event.user}</span>
          )}
          {event.action && (
            <span className="text-xs text-muted-foreground truncate">{event.action}</span>
          )}
        </div>

        {event.extracted_iocs.length > 0 && (
          <span className="text-xs px-1.5 py-0.5 bg-red-500/10 text-red-500 rounded font-medium">
            {event.extracted_iocs.length} IoC{event.extracted_iocs.length > 1 ? "s" : ""}
          </span>
        )}
      </button>

      {expanded && (
        <div className="px-4 pb-4 pl-16 space-y-3 border-t border-border/50 bg-accent/20">
          {/* Key fields */}
          <div className="grid grid-cols-2 gap-x-6 gap-y-1.5 mt-3">
            {event.timestamp && <Field label="Timestamp" value={event.timestamp} />}
            {event.source_ip && <Field label="Source IP" value={event.source_ip} />}
            {event.dest_ip && <Field label="Destination IP" value={event.dest_ip} />}
            {event.user && <Field label="User" value={event.user} />}
            {event.action && <Field label="Action" value={event.action} />}
            {event.outcome && <Field label="Outcome" value={event.outcome} />}
          </div>

          {/* IoCs */}
          {event.extracted_iocs.length > 0 && (
            <div>
              <p className="text-xs font-medium mb-1">Extracted IoCs <span className="text-muted-foreground font-normal">(click to select)</span></p>
              <div className="flex flex-wrap gap-1.5">
                {event.extracted_iocs.map((ioc) => {
                  const selected = selectedIocs.has(ioc);
                  return (
                    <button
                      key={ioc}
                      onClick={() => onToggleIoc(ioc)}
                      className={`text-xs font-mono px-2 py-0.5 rounded border transition-colors ${
                        selected
                          ? "bg-green-500/10 text-green-500 border-green-500/30"
                          : "bg-red-500/10 text-red-500 border-red-500/20 hover:border-red-500/40"
                      }`}
                    >
                      {selected && <span className="mr-1">&#10003;</span>}
                      {ioc}
                    </button>
                  );
                })}
              </div>
            </div>
          )}

          {/* Raw fields */}
          <div>
            <div className="flex items-center justify-between mb-1">
              <p className="text-xs font-medium">Raw Fields</p>
              <button
                onClick={handleCopy}
                className="flex items-center gap-1 px-2 py-0.5 text-xs text-muted-foreground hover:text-foreground hover:bg-accent rounded transition-colors"
              >
                {copied ? <Check className="h-3 w-3 text-green-500" /> : <Copy className="h-3 w-3" />}
                {copied ? "Copied" : "Copy"}
              </button>
            </div>
            <pre className="text-xs font-mono bg-background rounded p-3 overflow-x-auto border border-border max-h-40">
              {JSON.stringify(event.raw_fields, null, 2)}
            </pre>
          </div>
        </div>
      )}
    </div>
  );
}

function Field({ label, value }: { label: string; value: string }) {
  return (
    <div className="text-xs">
      <span className="text-muted-foreground">{label}: </span>
      <span className="font-mono">{value}</span>
    </div>
  );
}

function TimelineView({ events }: { events: NormalizedEvent[] }) {
  const withTimestamp = events.filter((e) => e.timestamp);
  if (withTimestamp.length === 0) return null;

  return (
    <div className="rounded-lg border border-border bg-card p-4">
      <h3 className="text-sm font-medium mb-3">Event Timeline</h3>
      <div className="relative pl-6 space-y-3">
        <div className="absolute left-2 top-1 bottom-1 w-0.5 bg-border" />
        {withTimestamp.map((event, i) => (
          <div key={i} className="relative flex items-start gap-3">
            <div className={`absolute -left-4 top-1.5 w-3 h-3 rounded-full border-2 border-background ${
              event.extracted_iocs.length > 0 ? "bg-red-500" : "bg-primary"
            }`} />
            <div className="flex-1 min-w-0">
              <span className="text-xs font-mono text-muted-foreground">{event.timestamp}</span>
              <div className="flex items-center gap-2 mt-0.5">
                {event.source_ip && <span className="text-xs font-mono">{event.source_ip}</span>}
                {event.action && <span className="text-xs text-muted-foreground truncate">— {event.action}</span>}
              </div>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}

export default function LogsPage() {
  const navigate = useNavigate();
  const [rawLog, setRawLog] = useState("");
  const [formatHint, setFormatHint] = useState<string>("");
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState<LogParseResponse | null>(null);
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

  const loadSample = (key: keyof typeof SAMPLE_LOGS) => {
    setRawLog(SAMPLE_LOGS[key]);
    setResult(null);
    setSelectedIocs(new Set());
  };

  const handleParse = async () => {
    if (!rawLog.trim()) return;
    setLoading(true);
    setError(null);
    setResult(null);

    try {
      const data = (await logsApi.parse(rawLog.trim(), formatHint || undefined)) as LogParseResponse;
      setResult(data);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Log parsing failed");
    } finally {
      setLoading(false);
    }
  };

  const formatInfo = result ? FORMAT_BADGES[result.detected_format] || FORMAT_BADGES.unknown : null;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold flex items-center gap-2">
          <FileText className="h-6 w-6 text-purple-500" />
          Log Parser & Normalizer
        </h1>
        <p className="text-muted-foreground mt-1">
          Auto-detect and normalize CEF, JSON, Syslog logs with IoC extraction and timeline view
        </p>
      </div>

      {/* Input */}
      <div className="space-y-3">
        <div className="flex items-center justify-between">
          <label className="text-sm font-medium">Raw Log Data</label>
          <div className="flex items-center gap-2">
            <span className="text-xs text-muted-foreground">Samples:</span>
            {Object.keys(SAMPLE_LOGS).map((key) => (
              <button
                key={key}
                onClick={() => loadSample(key as keyof typeof SAMPLE_LOGS)}
                className="text-xs px-2 py-1 rounded border border-border hover:bg-accent transition-colors"
              >
                {key.toUpperCase()}
              </button>
            ))}
          </div>
        </div>

        <textarea
          value={rawLog}
          onChange={(e) => setRawLog(e.target.value)}
          placeholder="Paste raw log entries here (one per line)..."
          className="w-full h-40 rounded-md border border-input bg-background p-4 text-sm font-mono resize-none focus:outline-none focus:ring-2 focus:ring-ring"
        />

        <div className="flex items-center gap-3">
          <button
            onClick={handleParse}
            disabled={loading || !rawLog.trim()}
            className="flex items-center gap-2 px-4 py-2 bg-primary text-primary-foreground rounded-md hover:bg-primary/90 disabled:opacity-50 transition-colors text-sm font-medium"
          >
            {loading ? <Loader2 className="h-4 w-4 animate-spin" /> : <Sparkles className="h-4 w-4" />}
            {loading ? "Parsing..." : "Parse Logs"}
          </button>

          <select
            value={formatHint}
            onChange={(e) => setFormatHint(e.target.value)}
            className="text-sm px-3 py-2 rounded-md border border-input bg-background focus:outline-none focus:ring-2 focus:ring-ring"
          >
            <option value="">Auto-detect format</option>
            <option value="cef">CEF</option>
            <option value="json">JSON</option>
            <option value="syslog">Syslog</option>
            <option value="xml">XML</option>
            <option value="csv">CSV</option>
          </select>
        </div>
      </div>

      {error && (
        <div className="rounded-md border border-destructive/30 bg-destructive/5 p-3 text-sm text-destructive">
          {error}
        </div>
      )}

      {/* Results */}
      {result && (
        <div className="space-y-4">
          {/* Summary bar */}
          <div className="rounded-lg border border-border bg-card p-4 flex items-center gap-4 flex-wrap">
            {formatInfo && (
              <span className={`text-xs px-2 py-1 rounded text-white font-medium ${formatInfo.color}`}>
                {formatInfo.label}
              </span>
            )}
            <span className="text-sm">{result.event_count} event{result.event_count !== 1 ? "s" : ""} parsed</span>
            {result.parse_errors.length > 0 && (
              <span className="text-xs text-yellow-500 flex items-center gap-1">
                <AlertTriangle className="h-3.5 w-3.5" />
                {result.parse_errors.length} error{result.parse_errors.length !== 1 ? "s" : ""}
              </span>
            )}
            <span className="text-xs text-muted-foreground">
              {result.events.reduce((sum, e) => sum + e.extracted_iocs.length, 0)} total IoCs extracted
            </span>
          </div>

          {/* Timeline */}
          <TimelineView events={result.events} />

          {/* Event table */}
          <div className="rounded-lg border border-border bg-card overflow-hidden">
            <div className="px-4 py-3 border-b border-border">
              <h3 className="text-sm font-medium">Normalized Events</h3>
            </div>
            {result.events.map((event, i) => (
              <EventRow key={i} event={event} index={i} selectedIocs={selectedIocs} onToggleIoc={toggleIoc} />
            ))}
          </div>

          {/* Parse errors */}
          {result.parse_errors.length > 0 && (
            <div className="rounded-lg border border-yellow-500/30 bg-yellow-500/5 p-4">
              <h3 className="text-sm font-medium text-yellow-500 mb-2">Parse Warnings</h3>
              {result.parse_errors.map((err, i) => (
                <p key={i} className="text-xs text-muted-foreground">{err}</p>
              ))}
            </div>
          )}
        </div>
      )}

      {/* Empty state */}
      {!result && !loading && !error && (
        <div className="rounded-lg border border-border bg-card">
          <div className="p-6 flex flex-col items-center justify-center h-48 text-muted-foreground">
            <FileText className="h-10 w-10 mb-3 opacity-30" />
            <p className="text-sm">Paste raw log data to auto-detect format and extract structured events</p>
          </div>
        </div>
      )}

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
            onClick={() => {
              const iocs = Array.from(selectedIocs);
              navigate("/ioc", { state: { iocs } });
            }}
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
