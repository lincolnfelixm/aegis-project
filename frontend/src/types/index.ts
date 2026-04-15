/**
 * Shared TypeScript types for the SOC AI Toolkit frontend.
 */

// --- Triage ---
export interface Alert {
  id: string;
  raw_data: Record<string, unknown>;
  source?: string;
  title?: string;
  created_at: string;
  triage_results: TriageResult[];
}

export interface TriageResult {
  id: string;
  alert_id: string;
  ai_provider: string;
  model_used: string;
  result: TriageOutput;
  analyst_feedback?: string;
  created_at: string;
}

export interface TriageOutput {
  analise_tecnica: string;
  five_w2h: {
    what: string;
    when: string;
    where: string;
    who: string;
    why: string;
    how: string;
    how_much: string;
  };
  iocs: string[];
  mitre_mapping: MITREMapping[];
  risk_score: number;
  severity: "P1" | "P2" | "P3" | "P4";
  decisao: string;
  plano_acao: {
    n1: string;
    n2: string;
    n3: string;
  };
}

export interface MITREMapping {
  technique: string;
  name: string;
  confidence: number;
}

// --- IoC ---
export interface IoCResult {
  id: string;
  indicator_type: string;
  indicator_value: string;
  confidence_score: number | null;
  sources: SourceResult[];
  enrichment_data?: Record<string, unknown>;
  created_at: string;
}

export interface SourceResult {
  source: string;
  found: boolean;
  malicious: boolean;
  score: number | null;
  raw_data: Record<string, unknown>;
  error?: string;
}

// --- Rules ---
export interface DetectionRule {
  id: string;
  title: string;
  description?: string;
  sigma_yaml?: string;
  conversions?: Record<string, string>;
  mitre_techniques?: string[];
  severity?: string;
  tags?: string[];
  version: number;
  created_at: string;
  updated_at: string;
}

// --- MITRE ATT&CK ---
export interface TechniqueMatch {
  technique_id: string;
  technique_name: string;
  tactic: string;
  confidence: number;
  reasoning: string;
}

export interface MITREMapResponse {
  techniques: TechniqueMatch[];
  raw_input: string;
  ai_provider: string;
}

export interface Tactic {
  id: string;
  name: string;
}

// --- Log Parser ---
export interface NormalizedEvent {
  timestamp?: string;
  source_ip?: string;
  dest_ip?: string;
  user?: string;
  action?: string;
  outcome?: string;
  raw_fields: Record<string, unknown>;
  extracted_iocs: string[];
}

export interface LogParseResponse {
  detected_format: string;
  events: NormalizedEvent[];
  event_count: number;
  parse_errors: string[];
}

// --- Reports ---
export interface ReportSection {
  heading: string;
  content: string;
}

export interface ReportResponse {
  id: string;
  title: string;
  template_type: string;
  sections: ReportSection[];
  markdown_content: string;
  ai_provider: string;
  generated_at: string;
  status: string;
}

export interface ReportTemplate {
  id: string;
  name: string;
  description: string;
}

// --- Playbooks ---
export interface PlaybookResponse {
  id: string;
  title: string;
  category?: string;
  markdown_content: string;
  ai_provider: string;
  generated_at: string;
  status: string;
}

export interface PlaybookTemplate {
  id: string;
  name: string;
  description: string;
}

// --- Severity ---
export interface SeverityFactor {
  value?: string;
  count?: number;
  weighted_score: number;
}

export interface SeverityResponse {
  severity: string;
  score: number;
  justification: string;
  sla_hours: number;
  escalation_path: string;
  factors: Record<string, SeverityFactor>;
}

// --- Health ---
export interface HealthStatus {
  status: string;
  environment: string;
  ai: {
    routing_strategy: string;
    ollama: {
      available: boolean;
      model: string;
      base_url: string;
    };
    anthropic: {
      configured: boolean;
      model: string;
    };
  };
}
