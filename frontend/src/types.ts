export type AgentId =
  | "orchestrator"
  | "strategy"
  | "research"
  | "ux"
  | "engineering"
  | "demo";

export type AgentStatus = "idle" | "thinking" | "awaiting";
export type StageStatus = "pending" | "active" | "awaiting" | "done" | "failed" | "cancelled";
export type RunStatus =
  | "queued"
  | "running"
  | "awaiting_decision"
  | "completed"
  | "failed"
  | "cancelled";

export interface BriefPayload {
  business_requirements: string;
  tools_inventory: string[];
  target_technology: string[];
  required_apis: string[];
  data_sources: string[];
}

export interface AgentRuntime {
  status: AgentStatus;
  message: string;
  tokens_in: number;
  tokens_out: number;
  confidence: number;
}

export interface StageNode {
  id: string;
  title: string;
  agent: AgentId;
  gate: boolean;
  status: StageStatus;
  summary: string;
  confidence: number | null;
  artifacts: string[];
}

export interface GraphEdge {
  id: string;
  source: string;
  target: string;
  active: boolean;
}

export interface Graph {
  nodes: StageNode[];
  edges: GraphEdge[];
}

export interface ProposalScore {
  business_fit: number;
  feasibility: number;
  time_to_value: number;
  scalability: number;
  risk: number;
}

export interface Proposal {
  id: string;
  archetype: "lean" | "balanced" | "enterprise" | string;
  name: string;
  tagline: string;
  summary: string;
  scope: string[];
  out_of_scope: string[];
  integrations: string[];
  architecture: string;
  architecture_bullets: string[];
  data_strategy: string;
  rag_source: string;
  risks: { risk: string; mitigation: string }[];
  kpis: string[];
  team: string;
  scores: ProposalScore;
  overall: number;
  recommended: boolean;
}

export interface EstimateRole {
  role: string;
  weeks: number;
  rate: number;
  cost: number;
}

export interface Estimate {
  proposal_id: string;
  proposal_name: string;
  archetype: string;
  roles: EstimateRole[];
  effort_weeks: number;
  team_size: number;
  timeline_weeks: number;
  subtotal: number;
  contingency: number;
  total: number;
  cost_low: number;
  cost_high: number;
  confidence: number;
  assumptions: string[];
}

export interface GateOption {
  id: string;
  label: string;
  description: string;
  meta?: string;
  recommended?: boolean;
}

export interface Gate {
  id: string;
  title: string;
  prompt: string;
  options: GateOption[];
  requested_at: string;
  note: string;
}

export interface ValidationCheck {
  name: string;
  passed: boolean;
  detail: string;
}

export interface Validation {
  checks: ValidationCheck[];
  passed: number;
  total: number;
}

export interface Metrics {
  started_at: string;
  finished_at: string | null;
  cost_usd: number;
  efficiency: number;
}

export interface ArtifactSummary {
  name: string;
  kind: string;
  meta?: Record<string, unknown>;
}

export interface RunDetail {
  id: string;
  project_id: string;
  project_name: string;
  status: RunStatus;
  stage: string;
  progress: number;
  created_at: string;
  updated_at: string;
  error: string | null;
  llm_mode: string;
  stages: StageNode[];
  agents: Record<string, AgentRuntime>;
  metrics: Metrics;
  proposals: Proposal[];
  estimates: Estimate[];
  accepted_proposal_id: string | null;
  gate: Gate | null;
  validation: Validation | null;
  rag_pack: { title: string; sources: number; eval_queries: number } | null;
  ux: { screens: string[]; components: number; wireframes: string[] } | null;
  workflow: { steps: number; epics: number; stories: number; narrative: string } | null;
  demo: { summary: string; preview: string; files: string[] } | null;
  prd: { title: string; summary: string; goals: number; stories: number } | null;
  decisions: Record<string, { action: string; proposal_id?: string; note?: string; at: string }>;
  tokens_in: number;
  tokens_out: number;
  cost_usd: number;
  artifacts: ArtifactSummary[];
  graph: Graph;
  recommendation_note: string;
}

export interface RunEvent {
  run_id: string;
  seq: number;
  type: string;
  payload: Record<string, any>;
  created_at: string;
}

export interface Project {
  id: string;
  name: string;
  brief: BriefPayload;
  created_at: string;
}

export interface ProjectSummary extends Project {
  source_count: number;
  latest_run: {
    id: string;
    status: RunStatus;
    stage: string;
    progress: number;
    updated_at: string;
  } | null;
}

export interface ProjectDetail extends Project {
  sources: {
    id: string;
    kind: string;
    label: string;
    preview: string;
    characters: number;
    created_at: string;
  }[];
  runs: {
    id: string;
    status: RunStatus;
    stage: string;
    progress: number;
    created_at: string;
    updated_at: string;
  }[];
}

export interface EmailProposalResult {
  status: "sent" | "saved" | "failed";
  detail: string;
  to: string;
  proposal_id: string | null;
  proposal_name: string | null;
  attachments: string[];
  outbox_path: string | null;
}

export interface Meta {
  agents: Record<string, { name: string; role: string; accent: string }>;
  stages: { id: string; title: string; agent: AgentId }[];
  llm_mode: string;
  model: string;
}
