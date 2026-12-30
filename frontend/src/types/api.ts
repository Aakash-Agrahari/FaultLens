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