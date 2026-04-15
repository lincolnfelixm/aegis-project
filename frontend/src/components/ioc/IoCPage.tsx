import { useState, useEffect } from "react";
import { useLocation } from "react-router-dom";
import { Search, Upload, Shield, AlertTriangle, CheckCircle, XCircle, Loader2, Info } from "lucide-react";
import { iocApi } from "@/lib/api";
import type { IoCResult, SourceResult } from "@/types";

function ScoreGauge({ score, label }: { score: number | null; label: string }) {
  if (score === null) return null;
  const color =
    score >= 70 ? "text-red-500" : score >= 40 ? "text-orange-500" : score >= 10 ? "text-yellow-500" : "text-green-500";
  const bg =
    score >= 70 ? "bg-red-500/10" : score >= 40 ? "bg-orange-500/10" : score >= 10 ? "bg-yellow-500/10" : "bg-green-500/10";

  return (
    <div className={`flex flex-col items-center p-4 rounded-lg ${bg}`}>
      <span className={`text-3xl font-bold ${color}`}>{Math.round(score)}</span>
      <span className="text-xs text-muted-foreground mt-1">{label}</span>
    </div>
  );
}

function SourceCard({ source }: { source: SourceResult }) {
  const statusIcon = source.error ? (
    <XCircle className="h-4 w-4 text-muted-foreground" />
  ) : source.malicious ? (
    <AlertTriangle className="h-4 w-4 text-red-500" />
  ) : source.found ? (
    <CheckCircle className="h-4 w-4 text-green-500" />
  ) : (
    <Info className="h-4 w-4 text-muted-foreground" />
  );

  const borderColor = source.error
    ? "border-muted"
    : source.malicious
      ? "border-red-500/30"
      : source.found
        ? "border-green-500/30"
        : "border-border";

  return (
    <div className={`rounded-md border ${borderColor} p-4`}>
      <div className="flex items-center justify-between mb-2">
        <div className="flex items-center gap-2">
          {statusIcon}
          <span className="font-medium text-sm capitalize">{source.source.replace("_", " ")}</span>
        </div>
        {source.score !== null && (
          <span
            className={`text-xs font-mono px-2 py-0.5 rounded ${
              source.score >= 50 ? "bg-red-500/10 text-red-500" : "bg-green-500/10 text-green-500"
            }`}
          >
            {Math.round(source.score)}%
          </span>
        )}
      </div>

      {source.error ? (
        <p className="text-xs text-muted-foreground">{source.error}</p>
      ) : !source.found ? (
        <p className="text-xs text-muted-foreground">Not found in this source</p>
      ) : (
        <div className="space-y-1">
          {/* Render key fields from raw_data */}
          {Object.entries(source.raw_data)
            .filter(([k, v]) => v !== null && v !== "" && k !== "whois" && !Array.isArray(v) && typeof v !== "object")
            .slice(0, 6)
            .map(([key, value]) => (
              <div key={key} className="flex justify-between text-xs">
                <span className="text-muted-foreground">{key.replace(/_/g, " ")}</span>
                <span className="font-mono truncate ml-2 max-w-[200px]">{String(value)}</span>
              </div>
            ))}
          {/* Array fields */}
          {Object.entries(source.raw_data)
            .filter(([, v]) => Array.isArray(v) && (v as unknown[]).length > 0)
            .slice(0, 2)
            .map(([key, value]) => (
              <div key={key} className="text-xs">
                <span className="text-muted-foreground">{key.replace(/_/g, " ")}: </span>
                <span className="font-mono">{(value as string[]).slice(0, 5).join(", ")}</span>
              </div>
            ))}
        </div>
      )}
    </div>
  );
}

export default function IoCPage() {
  const location = useLocation();
  const [query, setQuery] = useState("");
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState<IoCResult | null>(null);
  const [bulkResults, setBulkResults] = useState<IoCResult[]>([]);
  const [error, setError] = useState<string | null>(null);

  // Handle IoCs passed from Log Parser
  useEffect(() => {
    const state = location.state as { iocs?: string[] } | null;
    if (state?.iocs && state.iocs.length > 0) {
      // Clear navigation state so refresh doesn't re-trigger
      window.history.replaceState({}, "");
      handleBulkEnrich(state.iocs);
    }
  }, [location.state]);

  const handleBulkEnrich = async (iocs: string[]) => {
    setLoading(true);
    setError(null);
    setResult(null);
    setBulkResults([]);
    setQuery(iocs.join(", "));

    try {
      const data = await iocApi.enrichBulk(iocs.map((v) => ({ value: v })));
      const results = Array.isArray(data) ? data as IoCResult[] : [];
      setBulkResults(results);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Bulk enrichment failed");
    } finally {
      setLoading(false);
    }
  };

  const handleSearch = async () => {
    if (!query.trim()) return;
    setLoading(true);
    setError(null);
    setResult(null);

    try {
      const data = await iocApi.enrich(query.trim()) as IoCResult;
      setResult(data);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Enrichment failed");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold flex items-center gap-2">
          <Search className="h-6 w-6 text-blue-500" />
          IoC Enrichment
        </h1>
        <p className="text-muted-foreground mt-1">
          Enrich indicators of compromise from multiple OSINT sources in parallel
        </p>
      </div>

      {/* Search Bar */}
      <div className="flex gap-3">
        <div className="relative flex-1">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-muted-foreground" />
          <input
            type="text"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            onKeyDown={(e) => e.key === "Enter" && handleSearch()}
            placeholder="Enter IP, hash (MD5/SHA1/SHA256), domain, URL, or email..."
            className="w-full pl-10 pr-4 py-2.5 rounded-md border border-input bg-background text-sm focus:outline-none focus:ring-2 focus:ring-ring"
          />
        </div>
        <button
          onClick={handleSearch}
          disabled={loading}
          className="px-4 py-2 bg-primary text-primary-foreground rounded-md hover:bg-primary/90 disabled:opacity-50 transition-colors text-sm font-medium flex items-center gap-2"
        >
          {loading ? <Loader2 className="h-4 w-4 animate-spin" /> : null}
          {loading ? "Searching..." : "Enrich"}
        </button>
        <button className="px-4 py-2 border border-border rounded-md hover:bg-accent transition-colors text-sm flex items-center gap-2">
          <Upload className="h-4 w-4" /> Bulk CSV
        </button>
      </div>

      {/* Error */}
      {error && (
        <div className="rounded-md border border-destructive/30 bg-destructive/5 p-4 text-sm text-destructive">
          {error}
        </div>
      )}

      {/* Results */}
      {result && (
        <div className="space-y-6">
          {/* Summary header */}
          <div className="rounded-lg border border-border bg-card p-6">
            <div className="flex items-center justify-between flex-wrap gap-4">
              <div>
                <div className="flex items-center gap-2">
                  <Shield className="h-5 w-5 text-primary" />
                  <span className="font-mono text-lg">{result.indicator_value}</span>
                </div>
                <div className="flex gap-3 mt-2">
                  <span className="text-xs px-2 py-0.5 rounded-full bg-secondary text-secondary-foreground">
                    {result.indicator_type.replace("_", " ").toUpperCase()}
                  </span>
                  <span className="text-xs text-muted-foreground">
                    {result.sources.filter((s) => s.found).length} / {result.sources.length} sources returned data
                  </span>
                </div>
              </div>
              <ScoreGauge score={result.confidence_score} label="Confidence" />
            </div>
          </div>

          {/* Source Cards Grid */}
          <div>
            <h2 className="text-sm font-medium mb-3">Source Results</h2>
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
              {result.sources.map((source) => (
                <SourceCard key={source.source} source={source} />
              ))}
            </div>
          </div>
        </div>
      )}

      {/* Bulk results */}
      {bulkResults.length > 0 && (
        <div className="space-y-6">
          <p className="text-sm font-medium">{bulkResults.length} indicator{bulkResults.length > 1 ? "s" : ""} enriched</p>
          {bulkResults.map((r) => (
            <div key={r.indicator_value} className="space-y-4">
              <div className="rounded-lg border border-border bg-card p-6">
                <div className="flex items-center justify-between flex-wrap gap-4">
                  <div>
                    <div className="flex items-center gap-2">
                      <Shield className="h-5 w-5 text-primary" />
                      <span className="font-mono text-lg">{r.indicator_value}</span>
                    </div>
                    <div className="flex gap-3 mt-2">
                      <span className="text-xs px-2 py-0.5 rounded-full bg-secondary text-secondary-foreground">
                        {r.indicator_type.replace("_", " ").toUpperCase()}
                      </span>
                      <span className="text-xs text-muted-foreground">
                        {(r.sources || []).filter((s) => s.found).length} / {(r.sources || []).length} sources returned data
                      </span>
                    </div>
                  </div>
                  <ScoreGauge score={r.confidence_score} label="Confidence" />
                </div>
              </div>
              {(r.sources || []).length > 0 && (
                <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                  {r.sources.map((source) => (
                    <SourceCard key={source.source} source={source} />
                  ))}
                </div>
              )}
            </div>
          ))}
        </div>
      )}

      {/* Empty state */}
      {!result && !loading && !error && bulkResults.length === 0 && (
        <div className="rounded-lg border border-border bg-card p-8">
          <div className="flex flex-col items-center justify-center h-48 text-muted-foreground">
            <Search className="h-10 w-10 mb-3 opacity-30" />
            <p className="text-sm">Search for an IoC to see enrichment results</p>
            <p className="text-xs mt-1">Sources: VirusTotal, AbuseIPDB, Shodan, URLhaus, GreyNoise, IPinfo, AlienVault OTX</p>
          </div>
        </div>
      )}
    </div>
  );
}
