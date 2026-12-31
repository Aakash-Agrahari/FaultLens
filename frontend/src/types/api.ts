export interface User {
  id: string;
  email: string;
  created_at: string;
}

export interface LoginRequest {
  email: string;
  password: string;
}

export interface RegisterRequest {
  email: string;
  password: string;
}

export interface AuthTokenResponse {
  access_token: string;
  token_type: string;
}

export type IncidentSeverity =
  | "low"
  | "medium"
  | "high"
  | "critical";

export type IncidentStatus =
  | "open"
  | "investigating"
  | "resolved"
  | "closed";

export interface Incident {
  id: string;
  title: string;
  description: string;
  severity: IncidentSeverity;
  status: IncidentStatus;
  created_at: string;
}

export interface IncidentCreateRequest {
  title: string;
  description: string;
  severity?: IncidentSeverity;
}

export interface IncidentUpdateRequest {
  title?: string;
  description?: string;
  severity?: IncidentSeverity;
  status?: IncidentStatus;
}

export interface LogEntry {
  id: string;
  incident_id: string;
  source_file: string;
  line_number: number;
  timestamp: string | null;
  level: string;
  message: string;
  created_at: string;
}

export interface LogUploadResponse {
  incident_id: string;
  filename: string;
  total_lines: number;
  entries_created: number;
  level_counts: Record<string, number>;
}

export interface LogSummary {
  incident_id: string;
  total_entries: number;
  level_counts: Record<string, number>;
  first_timestamp: string | null;
  last_timestamp: string | null;
  recent_entries: LogEntry[];
}

export interface LogFinding {
  rule_id: string;
  title: string;
  severity: string;
  description: string;
  occurrences: number;
  evidence: LogEntry[];
}

export interface LogAnalysisResponse {
  incident_id: string;
  total_entries: number;
  analyzed_entries: number;
  findings: LogFinding[];
}

export interface LogCorrelationGroup {
  event_count: number;
  start_timestamp: string;
  end_timestamp: string;
  events: LogEntry[];
}

export interface LogCorrelationResponse {
  incident_id: string;
  analyzed_metrics: number;
  time_window_minutes: number;
  groups: LogCorrelationGroup[];
  truncated: boolean;
}

export interface AnomalyFinding {
  bucket_start: string;
  bucket_end: string;
  event_count: number;
  baseline_count: number;
  threshold: number;
  evidence: LogEntry[];
}

export interface LogAnomalyResponse {
  incident_id: string;
  analyzed_entries: number;
  buckets_analyzed: number;
  bucket_size_minutes: number;
  anomalies: AnomalyFinding[];
  truncated: boolean;
}

export interface RootCauseAnalysis {
  likely_root_cause: string;
  confidence: number;
  explanation: string;
  supporting_evidence: string[];
  alternative_causes: string[];
  recommended_actions: string[];
  missing_information: string[];
}

export interface AIGenerationMetadata {
  provider: string;
  model: string;
  usage: Record<string, unknown> | null;
  finish_reason: string | null;
}

export interface ModelDiscoveryMetadata {
  total_discovered: number;
  provider_discovery_failures: string[];
}

export interface AIInvestigationResponse {
  investigation_id: string;
  incident_id: string;
  status: string;
  analysis: RootCauseAnalysis;
  generation: AIGenerationMetadata;
  model_discovery: ModelDiscoveryMetadata;
  workflow_status: string | null;
  workflow_result: Record<string, unknown> | null;
}

export interface AIInvestigationHistoryItem {
  investigation_id: string;
  status: string;
  analysis: RootCauseAnalysis | null;
  provider: string | null;
  model: string | null;
  usage: Record<string, unknown> | null;
  error_message: string | null;
  created_at: string;
  completed_at: string | null;
}

export interface AIInvestigationHistoryResponse {
  incident_id: string;
  total: number;
  investigations: AIInvestigationHistoryItem[];
}

export interface IncidentInvestigationResponse {
  incident_id: string;
  generated_at: string;
  summary: LogSummary;
  pattern_analysis: LogAnalysisResponse;
  correlations: LogCorrelationResponse;
  anomalies: LogAnomalyResponse;
}

export type ApprovalStatus = "pending" | "approved" | "rejected" | "expired";

export interface ApprovalRequest {
  id: string;
  incident_id: string;
  tool_call_id: string;
  tool_name: string;
  arguments: Record<string, unknown>;
  status: ApprovalStatus;
  decision_reason: string | null;
  expires_at: string;
  created_at: string;
  decided_at: string | null;
}

export interface ApprovalDecisionRequest {
  reason?: string | null;
}

