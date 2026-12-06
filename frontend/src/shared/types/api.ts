/** Types TypeScript stricts alignés sur les contrats OpenAPI `/api/v1` du backend. */

export type UserRole = "intern" | "employee" | "expert" | "manager" | "director" | "admin";
export type VisibilityLevel = "public" | "summary_only" | "restricted";
export type UrgencyLevel = "normal" | "high" | "critical";
export type MessagingChannel = "copy" | "mailto" | "teams" | "slack" | "mattermost" | "tchap";
export type AvailabilityStatus = "open" | "urgent_only" | "focus";
export type QuestionStatus = "open" | "resolved" | "unresolved" | "unknown";
export type QuestionVisibility = "public" | "restricted";
export type InitiativeStatus =
  | "idea"
  | "pending_validation"
  | "scoping"
  | "in_progress"
  | "deployed"
  | "archived";

export interface PublicSourceWeights {
  initiatives: number;
  skills: number;
  job_description: number;
}

export interface PublicRuntimeConfig {
  app_title: string;
  app_version: string;
  embedding_provider: string;
  embedding_dimension: number;
  organization_name: string;
  default_locale: string;
  auth_mode: "dev_local" | "oidc";
  allowed_visibility_levels: VisibilityLevel[];
  manager_validation_required: boolean;
  require_archive_reason: boolean;
  duplicate_threshold: number;
  synergy_threshold: number;
  status_labels: Record<InitiativeStatus, string>;
  critical_friend_enabled: boolean;
  default_weekly_quota: number;
  high_load_badge_ratio: number;
  focus_default_duration_days: number;
  focus_cooldown_days: number;
  focus_max_duration_days_by_role: Record<UserRole, number>;
  urgency_enabled: boolean;
  urgency_levels: UrgencyLevel[];
  require_reason_for_critical: boolean;
  default_temporary_question_ttl_days: number;
  enabled_messaging_channels: MessagingChannel[];
  default_messaging_channel: MessagingChannel;
  solicitation_nominative_ttl_days: number;
  scoring_source_weights: PublicSourceWeights;
}

export interface AuthenticatedUser {
  id: string;
  email: string;
  full_name: string;
  role: UserRole;
  hierarchy_level: number;
  department_id: string;
  department_name: string;
  job_title: string | null;
  group_ids: string[];
  group_codes: string[];
  is_manager_or_admin: boolean;
  is_admin: boolean;
}

export interface DevUserOption {
  id: string;
  email: string;
  full_name: string;
  role: UserRole;
  hierarchy_level: number;
  department_name: string;
  job_title: string | null;
  availability_status: string;
  group_codes: string[];
  demo_hint: string;
}

export interface Department {
  id: string;
  code: string;
  name: string;
  site_location: string | null;
  parent_department_id: string | null;
}

export interface SecurityGroup {
  id: string;
  code: string;
  name: string;
  description: string | null;
}

export interface JobDescription {
  id: string;
  department_id: string;
  department_name: string;
  title: string;
  summary: string;
  responsibilities: string;
  updated_at: string;
}

export interface Skill {
  id: string;
  slug: string;
  name: string;
  category: string;
  synonyms: string[];
  description: string;
}

export interface UserSkill {
  id: string;
  skill_id: string;
  skill_name: string;
  skill_slug: string;
  category: string;
  synonyms: string[];
  proficiency_level: number;
  source: "sirh" | "connector_inferred" | "self_declared";
  is_validated_by_user: boolean;
  is_hidden_by_user: boolean;
  last_practiced_at: string;
}

export interface UserDirectoryItem {
  id: string;
  email: string;
  full_name: string;
  role: UserRole;
  hierarchy_level: number;
  department_id: string;
  department_name: string;
  job_description_id: string | null;
  job_title: string | null;
  manager_id: string | null;
  availability_status: AvailabilityStatus;
  departure_date: string | null;
  is_volunteer_reviewer: boolean;
  group_codes: string[];
}

export interface ContactLink {
  channel: MessagingChannel;
  label: string;
  url: string | null;
  is_copy_only: boolean;
}

export interface ContextualizedContact {
  subject: string;
  message: string;
  default_channel: MessagingChannel;
  links: ContactLink[];
}

export interface SmoothingBreakdown {
  load_7d: number;
  weekly_quota_max: number;
  load_ratio: number;
  is_heavily_solicited: boolean;
  effective_availability: AvailabilityStatus;
  focus_until: string | null;
  load_multiplier: number;
  availability_multiplier: number;
  combined_multiplier: number;
  badges: string[];
}

export interface UrgencyCheckResult {
  allowed: boolean;
  level: UrgencyLevel;
  reason: string | null;
}

export interface SimilarQuestion {
  id: string;
  question_text: string;
  status: QuestionStatus;
  similarity_score: number;
  vector_score: number;
  lexical_score: number;
  ranking_score: number;
  usefulness_score: number;
  my_vote: boolean | null;
  is_temporary: boolean;
  expires_at: string | null;
  is_expired: boolean;
  visibility: QuestionVisibility;
  allowed_group_codes: string[];
  is_private_ephemeral: boolean;
  validity_label: string;
  resolution_notes: string | null;
  resolution_links: string[];
  resolution_attachment_ref: string | null;
  final_referent_id: string | null;
  final_referent_name: string | null;
  final_referent_job_title: string | null;
  final_referent_department: string | null;
  reroute_count: number;
  created_at: string;
  contact: ContextualizedContact | null;
}

export interface MatchEvidence {
  source: "initiative" | "skill" | "job_description" | "rerouting";
  label: string;
  detail: string | null;
  score: number;
  vector_score: number | null;
  lexical_score: number | null;
  entity_id: string | null;
  status: string | null;
  visibility: string | null;
}

export interface ScoreBreakdown {
  final_score: number;
  hybrid_score: number;
  initiatives_score: number;
  skills_score: number;
  job_description_score: number;
  weighted_initiatives: number;
  weighted_skills: number;
  weighted_job_description: number;
  rerouting_bonus: number;
  freshness_factor: number;
  smoothing_factor: number;
  hierarchy_factor: number;
  formula_summary: string;
}

export interface ExpertRecommendation {
  user_id: string;
  full_name: string;
  email: string;
  role: UserRole;
  hierarchy_level: number;
  department_id: string;
  department_name: string;
  job_description_id: string | null;
  job_title: string | null;
  is_volunteer_reviewer: boolean;
  score: number;
  breakdown: ScoreBreakdown;
  shield: SmoothingBreakdown;
  urgency_check: UrgencyCheckResult;
  evidence: MatchEvidence[];
  contact: ContextualizedContact;
}

export interface AskSearchResponse {
  query: string;
  urgency_level: UrgencyLevel;
  similar_questions: SimilarQuestion[];
  experts: ExpertRecommendation[];
  embedding_model: string;
  total_candidates_evaluated: number;
}

export interface RerouteStep {
  id: string;
  step_order: number;
  from_user_id: string;
  from_user_name: string;
  to_user_id: string;
  to_user_name: string;
  redirected_by_name: string | null;
  reason: string | null;
  created_at: string;
}

export interface Question {
  id: string;
  author_id: string | null;
  author_name: string | null;
  department_name: string | null;
  question_text: string;
  initial_referent_id: string | null;
  initial_referent_name: string | null;
  final_referent_id: string | null;
  final_referent_name: string | null;
  final_referent_email: string | null;
  status: QuestionStatus;
  resolution_notes: string | null;
  resolution_links: string[];
  resolution_attachment_ref: string | null;
  is_temporary: boolean;
  expires_at: string | null;
  is_expired: boolean;
  visibility: QuestionVisibility;
  allowed_group_codes: string[];
  is_private_ephemeral: boolean;
  usefulness_score: number;
  my_vote: boolean | null;
  reroute_count: number;
  created_at: string;
  updated_at: string;
}

export interface QuestionDetail extends Question {
  reroutes: RerouteStep[];
  contact: ContextualizedContact | null;
}

export interface Solicitation {
  id: string;
  question_id: string | null;
  question_text: string | null;
  question_status: string | null;
  resolution_notes: string | null;
  resolution_links: string[];
  resolution_attachment_ref: string | null;
  requester_id: string | null;
  requester_name: string | null;
  target_user_id: string | null;
  target_name: string | null;
  target_department_name: string;
  requester_department_name: string;
  direction: "sent" | "received";
  urgency_level: UrgencyLevel;
  channel: MessagingChannel;
  status: string;
  was_useful: boolean | null;
  created_at: string;
  contact: ContextualizedContact | null;
}

export interface InitiativeMember {
  user_id: string;
  full_name: string;
  email: string;
  department_name: string;
  role: "initiator" | "co_initiator" | "lead" | "contributor" | "reviewer";
  joined_at: string;
}

export interface InitiativeLink {
  id: string;
  source_initiative_id: string;
  source_title: string;
  target_initiative_id: string;
  target_title: string;
  link_type: string;
  similarity_score: number | null;
  notes: string | null;
  created_at: string;
}

export interface Initiative {
  id: string;
  title: string;
  public_summary: string;
  full_description: string | null;
  is_summary_redacted: boolean;
  visibility: VisibilityLevel;
  allowed_group_codes: string[];
  status: InitiativeStatus;
  status_label: string;
  archive_reason: string | null;
  department_id: string;
  department_name: string;
  created_by: string;
  created_by_name: string;
  created_at: string;
  validated_by_name: string | null;
  validated_at: string | null;
  validation_comment: string | null;
  updated_at: string;
  skills: string[];
  co_initiators: string[];
}

export interface InitiativeDetail extends Initiative {
  members: InitiativeMember[];
  links: InitiativeLink[];
}

export interface SimilarityMatch {
  initiative_id: string;
  title: string;
  public_summary: string;
  status: InitiativeStatus;
  status_label: string;
  archive_reason: string | null;
  visibility: VisibilityLevel;
  department_name: string;
  created_by_name: string;
  created_at: string;
  similarity_score: number;
  match_kind: "duplicate" | "synergy";
}

export interface SimilarityCheckResponse {
  duplicate_threshold: number;
  synergy_threshold: number;
  duplicates: SimilarityMatch[];
  synergies: SimilarityMatch[];
}

export interface CriticalFriend {
  user_id: string;
  full_name: string;
  email: string;
  department_name: string;
  job_title: string | null;
  complementary_skills: string[];
  availability_status: string;
  reason: string;
}

export interface UserProfile {
  id: string;
  email: string;
  full_name: string;
  role: UserRole;
  hierarchy_level: number;
  department_id: string;
  department_name: string;
  job_title: string | null;
  availability_status: AvailabilityStatus;
  focus_until: string | null;
  last_focus_ended_at: string | null;
  focus_cooldown_until: string | null;
  focus_cooldown_days: number;
  max_focus_days_for_role: number;
  default_focus_days: number;
  weekly_quota_max: number;
  is_volunteer_reviewer: boolean;
  departure_date: string | null;
  group_codes: string[];
  shield: SmoothingBreakdown;
  skills: UserSkill[];
}

export interface HandoverKit {
  user_id: string;
  full_name: string;
  email: string;
  department_name: string;
  job_title: string | null;
  departure_date: string | null;
  validated_skills: string[];
  initiatives: {
    id: string;
    title: string;
    status: string;
    visibility: string;
    roles: string[];
  }[];
  recurring_questions: {
    id: string;
    question_text: string;
    status: string;
    usefulness_score: number;
    has_resolution_notes: boolean;
    created_at: string;
  }[];
  suggested_successors: {
    user_id: string;
    full_name: string;
    email: string;
    department_name: string;
    job_title: string | null;
    shared_skills: string[];
    overlap_ratio: number;
    same_department: boolean;
  }[];
  generated_at: string;
}

export interface ActiveConfig {
  runtime_config_hash: string;
  build: Record<string, unknown>;
  runtime: Record<string, unknown>;
}

export interface Diagnostics {
  db_status: string;
  pgvector_enabled: boolean;
  embeddings: {
    status: string;
    provider: string;
    model: string;
    dimension: number;
    offline_enforced: boolean;
  } | null;
  embeddings_error: string | null;
  totals: Record<string, number>;
  solicitations_pending_purge: number;
  solicitations_anonymized: number;
  inbound_connectors: {
    name: string;
    enabled: boolean;
    schedule_cron: string;
    mode: string;
    status: string;
  }[];
  recent_department_flows: {
    period_week: string;
    source_department_name: string;
    target_department_name: string;
    skill_name: string | null;
    solicitation_count: number;
    resolved_count: number;
    rerouted_count: number;
  }[];
  individual_rankings_exposed: boolean;
}

export interface PurgeReport {
  ttl_days: number;
  cutoff_utc: string;
  anonymized_solicitations_count: number;
  executed_at: string;
}

export interface MaintenanceReport {
  expired_focus_users_reset: number;
  expired_questions_marked: number;
  flow_aggregates_upserted: number;
  executed_at: string;
}
