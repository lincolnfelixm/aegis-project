import { useState, useEffect } from "react";
import {
  Settings,
  Key,
  ExternalLink,
  Loader2,
  CheckCircle,
  Save,
  Eye,
  EyeOff,
  Cpu,
} from "lucide-react";
import { settingsApi } from "@/lib/api";

interface ApiKeyStatus {
  id: string;
  name: string;
  description: string;
  signup_url: string;
  is_set: boolean;
  masked_key: string | null;
}

interface CloudProviderOption {
  id: string;
  name: string;
  description: string;
}

export default function SettingsPage() {
  const [keys, setKeys] = useState<ApiKeyStatus[]>([]);
  const [edits, setEdits] = useState<Record<string, string>>({});
  const [visible, setVisible] = useState<Record<string, boolean>>({});
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [success, setSuccess] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const [cloudProvider, setCloudProvider] = useState("anthropic");
  const [cloudOptions, setCloudOptions] = useState<CloudProviderOption[]>([]);
  const [switchingProvider, setSwitchingProvider] = useState(false);

  useEffect(() => {
    loadKeys();
    loadCloudProvider();
  }, []);

  const loadKeys = async () => {
    setLoading(true);
    try {
      const data = (await settingsApi.getApiKeys()) as { keys: ApiKeyStatus[] };
      setKeys(data.keys);
      setEdits({});
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to load API keys");
    } finally {
      setLoading(false);
    }
  };

  const loadCloudProvider = async () => {
    try {
      const data = await settingsApi.getCloudProvider();
      setCloudProvider(data.active);
      setCloudOptions(data.options);
    } catch {
      // non-critical — defaults will show
    }
  };

  const handleProviderSwitch = async (provider: string) => {
    setSwitchingProvider(true);
    setSuccess(null);
    setError(null);
    try {
      await settingsApi.setCloudProvider(provider);
      setCloudProvider(provider);
      setSuccess(`Switched cloud provider to ${cloudOptions.find((o) => o.id === provider)?.name ?? provider}`);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to switch provider");
    } finally {
      setSwitchingProvider(false);
    }
  };

  const handleChange = (id: string, value: string) => {
    setEdits((prev) => ({ ...prev, [id]: value }));
    setSuccess(null);
  };

  const toggleVisibility = (id: string) => {
    setVisible((prev) => ({ ...prev, [id]: !prev[id] }));
  };

  const hasChanges = Object.keys(edits).length > 0;

  const handleSave = async () => {
    if (!hasChanges) return;
    setSaving(true);
    setError(null);
    setSuccess(null);

    try {
      const resp = (await settingsApi.updateApiKeys(edits)) as { message: string };
      setSuccess(resp.message);
      await loadKeys();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to save API keys");
    } finally {
      setSaving(false);
    }
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center h-[60vh]">
        <Loader2 className="h-6 w-6 animate-spin text-muted-foreground" />
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div>
        <h1 className="text-2xl font-bold flex items-center gap-2">
          <Settings className="h-6 w-6 text-muted-foreground" />
          Settings
        </h1>
        <p className="text-muted-foreground mt-1">
          Configure API keys for OSINT providers and AI services
        </p>
      </div>

      {/* Success */}
      {success && (
        <div className="rounded-md border border-green-500/30 bg-green-500/5 p-4 text-sm text-green-500 flex items-center gap-2">
          <CheckCircle className="h-4 w-4" />
          {success}
        </div>
      )}

      {/* Error */}
      {error && (
        <div className="rounded-md border border-destructive/30 bg-destructive/5 p-4 text-sm text-destructive">
          {error}
        </div>
      )}

      {/* Cloud AI Provider selector */}
      {cloudOptions.length > 0 && (
        <div className="rounded-lg border border-border bg-card">
          <div className="px-6 py-4 border-b border-border">
            <h2 className="text-sm font-semibold flex items-center gap-2">
              <Cpu className="h-4 w-4" />
              Cloud AI Provider
            </h2>
            <p className="text-xs text-muted-foreground mt-1">
              Select which cloud AI model to use for complex tasks like triage, rule generation, and reports.
            </p>
          </div>
          <div className="px-6 py-4 grid grid-cols-1 md:grid-cols-3 gap-3">
            {cloudOptions.map((opt) => {
              const isActive = opt.id === cloudProvider;
              return (
                <button
                  key={opt.id}
                  onClick={() => !isActive && handleProviderSwitch(opt.id)}
                  disabled={switchingProvider}
                  className={`relative rounded-md border p-4 text-left transition-all ${
                    isActive
                      ? "border-primary bg-primary/5 ring-1 ring-primary"
                      : "border-border hover:border-primary/40 hover:bg-accent/50"
                  } ${switchingProvider ? "opacity-60" : ""}`}
                >
                  <div className="flex items-center justify-between mb-1">
                    <span className="text-sm font-medium">{opt.name}</span>
                    {isActive && (
                      <span className="text-xs px-1.5 py-0.5 rounded bg-primary/10 text-primary">
                        Active
                      </span>
                    )}
                  </div>
                  <p className="text-xs text-muted-foreground">{opt.description}</p>
                </button>
              );
            })}
          </div>
        </div>
      )}

      {/* API Keys section */}
      <div className="rounded-lg border border-border bg-card">
        <div className="px-6 py-4 border-b border-border">
          <h2 className="text-sm font-semibold flex items-center gap-2">
            <Key className="h-4 w-4" />
            API Keys
          </h2>
          <p className="text-xs text-muted-foreground mt-1">
            Keys are stored in the server .env file and never sent to the browser in full.
          </p>
        </div>

        <div className="divide-y divide-border">
          {keys.map((key) => {
            const isEditing = key.id in edits;
            const inputValue = isEditing ? edits[key.id] : "";
            const isVisible = visible[key.id] ?? false;

            return (
              <div key={key.id} className="px-6 py-4">
                <div className="flex items-start justify-between gap-4">
                  <div className="min-w-0 flex-1">
                    <div className="flex items-center gap-2">
                      <span className="text-sm font-medium">{key.name}</span>
                      {key.is_set ? (
                        <span className="text-xs px-1.5 py-0.5 rounded bg-green-500/10 text-green-500">
                          Configured
                        </span>
                      ) : (
                        <span className="text-xs px-1.5 py-0.5 rounded bg-muted text-muted-foreground">
                          Not configured
                        </span>
                      )}
                    </div>
                    <p className="text-xs text-muted-foreground mt-0.5">
                      {key.description}
                    </p>
                    {key.is_set && key.masked_key && !isEditing && (
                      <p className="text-xs font-mono text-muted-foreground mt-1">
                        {key.masked_key}
                      </p>
                    )}
                  </div>
                  <a
                    href={key.signup_url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="text-xs text-primary hover:underline flex items-center gap-1 shrink-0 mt-0.5"
                  >
                    Get key <ExternalLink className="h-3 w-3" />
                  </a>
                </div>

                {/* Input */}
                <div className="mt-3 relative">
                  <input
                    type={isVisible ? "text" : "password"}
                    value={inputValue}
                    onChange={(e) => handleChange(key.id, e.target.value)}
                    placeholder={key.is_set ? "Enter new key to replace..." : "Paste your API key..."}
                    className="w-full pr-10 px-3 py-2 rounded-md border border-input bg-background text-sm font-mono focus:outline-none focus:ring-2 focus:ring-ring"
                  />
                  <button
                    type="button"
                    onClick={() => toggleVisibility(key.id)}
                    className="absolute right-2 top-1/2 -translate-y-1/2 p-1 rounded hover:bg-accent text-muted-foreground"
                    aria-label={isVisible ? "Hide key" : "Show key"}
                  >
                    {isVisible ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                  </button>
                </div>
              </div>
            );
          })}
        </div>
      </div>

      {/* Save button */}
      <div className="flex justify-end">
        <button
          onClick={handleSave}
          disabled={!hasChanges || saving}
          className="px-4 py-2 bg-primary text-primary-foreground rounded-md hover:bg-primary/90 disabled:opacity-50 transition-colors text-sm font-medium flex items-center gap-2"
        >
          {saving ? <Loader2 className="h-4 w-4 animate-spin" /> : <Save className="h-4 w-4" />}
          {saving ? "Saving..." : "Save changes"}
        </button>
      </div>
    </div>
  );
}
