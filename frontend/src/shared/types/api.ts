// Types miroir des schémas Pydantic backend (app/modules/*/schemas.py)

export interface AuthenticatedUser {
  id: string
  email: string
  full_name: string
  role: 'intern' | 'employee' | 'expert' | 'manager' | 'director' | 'admin'
  hierarchy_level: number
  department_id: string | null
  department_name: string | null
  job_title: string | null
  group_ids: string[]
  group_codes: string[]
  is_manager_or_admin: boolean
  is_admin: boolean
}

export interface DevUserOption {
  id: string
  email: string
  full_name: string
  role: string
  hierarchy_level: number
  department_name: string | null
  job_title: string | null
  availability_status: string
  group_codes: string[]
}

export interface PublicConfig {
  organization: { name: string; default_locale: string; allowed_visibility_levels: string[] }
  auth: { mode: string }
  initiatives: { manager_validation_required: boolean; status_labels: Record<string, string> }
  shield_fairness: { default_weekly_quota: number; high_load_badge_ratio: number }
  compliance: { solicitation_nominative_ttl_days: number }
  connectors: { messaging: { enabled_channels: string[]; default_channel: string } }
}

export type UrgencyLevel = 'normal' | 'high' | 'critical'

export interface AskSearchIn {
  query: string
  urgency_level: UrgencyLevel
  urgency_reason?: string | null
  department_id?: string | null
  job_description_id?: string | null
  include_expired_questions?: boolean
}

export interface MatchEvidence {
  source: 'initiative' | 'skill' | 'job_description' | 'rerouting'
  label: string
  detail: string
  score: number
  vector_score?: number | null
  lexical_score?: number | null
  entity_id?: string | null
  status?: string | null
  visibility?: string | null
}

export interface ScoreBreakdown {
  final_score: number
  hybrid_score: number
  initiatives_score: number
  skills_score: number
  job_description_score: number
  weighted_initiatives: number
  weighted_skills: number
  weighted_job_description: number
  rerouting_bonus: number
  freshness_factor: number
  smoothing_factor: number
  hierarchy_factor: number
  formula_summary: string
}

export interface ShieldInfo {
  combined_multiplier: number
  load_7d: number
  weekly_quota_max: number
  is_high_load: boolean
  is_focus: boolean
  is_urgency_only: boolean
  labels: string[]
}

export interface ExpertRecommendation {
  user_id: string
  full_name: string
  email: string
  role: string
  hierarchy_level: number
  department_id: string | null
  department_name: string | null
  job_title: string | null
  score: number
  breakdown: ScoreBreakdown
  shield: ShieldInfo
  urgency_allowed: boolean
  evidence: MatchEvidence[]
  contact_href: string | null
}

export interface SimilarQuestion {
  id: string
  question_text: string
  status: string
  similarity_score: number
  vector_score: number
  lexical_score: number
  ranking_score: number
  usefulness_score: number
  is_temporary: boolean
  expires_at: string | null
  is_expired: boolean
  validity_label: string
  reroute_count: number
  final_referent_name: string | null
  created_at: string
}

export interface AskSearchOut {
  query: string
  urgency_level: string
  similar_questions: SimilarQuestion[]
  experts: ExpertRecommendation[]
  embedding_model: string
  total_candidates_evaluated: number
}

export interface InitiativeOut {
  id: string
  title: string
  public_summary: string
  full_description: string | null
  is_summary_redacted: boolean
  visibility: 'public' | 'summary_only' | 'restricted'
  status: string
  status_label: string
  department_name: string | null
  created_by_name: string | null
  created_at: string
}

export interface QuestionOut {
  id: string
  question_text: string
  status: string
  usefulness_score: number
  is_temporary: boolean
  expires_at: string | null
  is_expired: boolean
  created_at: string
}

export interface SkillOut {
  id: string
  name: string
  category: string
  synonyms: string[]
}

export interface UserSkillOut {
  skill: SkillOut
  proficiency_level: number
  validation_status: 'pending' | 'validated' | 'masked'
  last_practiced_at: string | null
}

export interface DepartmentOut {
  id: string
  code: string
  name: string
  site_location: string | null
}

export interface SecurityGroupOut {
  id: string
  code: string
  name: string
}

export interface ReferenceData {
  departments: DepartmentOut[]
  groups: SecurityGroupOut[]
}

export interface ApiErrorBody {
  error: { code: string; message: string; details?: unknown }
}
