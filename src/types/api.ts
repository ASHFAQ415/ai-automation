export interface ContactEvaluation {
  score: number;
  temperature: 'HOT' | 'WARM' | 'COLD' | string;
  summary: string;
  suggested_stack: string;
  recommended_action?: string;
}

export interface ContactLeadPayload {
  type: 'lead';
  name: string;
  phone: string;
  email: string;
  requirement: string;
  budget: string;
  timeline: string;
}

export interface ContactLeadResponse {
  success: boolean;
  message: string;
  ai_evaluation?: ContactEvaluation;
  whatsapp_url?: string;
}

export interface ChatMessage {
  role: 'user' | 'assistant';
  content: string;
}

export interface ContactChatResponse {
  success: boolean;
  reply: string;
}

export interface LeadPlan {
  title?: string;
  target_deliverable?: string;
  core_features?: string[];
  roadmap?: string[];
  estimated_hours?: number;
  estimated_cost?: string;
}

export interface Lead {
  id: number;
  name: string;
  company?: string | null;
  email?: string | null;
  phone?: string | null;
  contact?: string | null;
  requirement: string;
  budget?: string | null;
  timeline?: string | null;
  source?: string | null;
  score: number;
  temperature: string;
  status: string;
  payment_status?: string | null;
  ai_rationale?: string | null;
  plan?: LeadPlan | null;
  created_at?: string;
}

export interface CreateLeadPayload {
  name: string;
  company?: string;
  email?: string;
  phone?: string;
  contact?: string;
  requirement?: string;
  message?: string;
  budget?: string;
  timeline?: string;
  source: string;
}

export interface SystemStats {
  total_leads: number;
  hot_deals: number;
  pending_approvals: number;
  built_projects: number;
  pipeline_value_inr?: number;
}

export interface HealthReadyResponse {
  status: 'APPLICATION_HEALTHY' | 'APPLICATION_DEGRADED' | string;
  checks?: Record<string, unknown>;
  version?: string;
}

export interface ProjectDeliverable {
  id: number;
  slug?: string;
  name?: string;
  project_name: string;
  project_path: string;
  client_name?: string;
  status: string;
  progress_percent: number;
  assigned_port?: number;
  files?: string[];
  build_logs?: string;
  created_at?: string;
}

export interface DotSpec {
  name: string;
  title?: string;
  description?: string;
  persona?: string;
  skills?: string[];
  commands?: string[];
  writes?: boolean;
}

export interface AgentNodeStatus {
  id: string;
  name: string;
  status: string;
  description: string;
  runs_total?: number;
}

export interface AgentsStatusResponse {
  llm_tier: {
    tier: number | string;
    label: string;
  };
  summary: {
    health_pct: number;
    total: number;
  };
  uptime: string;
  platform: string;
  tiers: Record<string, AgentNodeStatus[]>;
}

export interface FaltuCommandResponse {
  executive_briefing: string;
  voice_script?: string;
  total_elapsed_seconds: number;
  subagents?: {
    market_scout?: { summary?: string };
    client_liaison?: { recommendations?: string[] };
    hardware_sentry?: { gpu_status?: string; disk_free_gb?: number };
    finance_cfo?: { captured_revenue_inr?: string; pipeline_potential_inr?: string };
    code_engineer?: { projects_count?: number };
    executive_scheduler?: { priority_matrix?: Array<{ action?: string }> };
  };
}

export interface OrbitalShell {
  id: string;
  name: string;
  radius: number;
  inclination: number;
  speed: number;
  color: string;
}

export interface OrbitalNode {
  id: string;
  name: string;
  role: string;
  category?: string;
  pod_type: string;
  orbit_radius: number;
  speed: number;
  phase?: number;
  color: string;
  provider?: string;
  slash_cmd?: string;
}

export interface OrbitalTopologyResponse {
  shells: OrbitalShell[];
  nodes: OrbitalNode[];
  links: Array<Record<string, unknown>>;
  spatial_live?: {
    altitude_km?: number;
  };
}

export interface WsNotification {
  type?: string;
  message?: string;
  data?: {
    lead_id?: number;
    [key: string]: unknown;
  };
}
