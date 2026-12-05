export interface Company {
  company_id: number;
  name: string;
  description?: string | null;
  company_size?: number | null;
  country?: string | null;
  state?: string | null;
  city?: string | null;
  url?: string | null;
}

export interface JobSummary {
  job_id: number;
  title: string;
  location: string;
  formatted_work_type: string;
  formatted_experience_level: string;
  remote_allowed: boolean;
  normalized_salary?: number | null;
  currency?: string | null;
  company?: Company | null;
  skills: string[];
  relevance_score?: number | null;
  semantic_score?: number | null;
  keyword_score?: number | null;
  skill_match_score?: number | null;
}

export interface JobDetail extends JobSummary {
  description: string;
  min_salary?: number | null;
  med_salary?: number | null;
  max_salary?: number | null;
  pay_period?: string | null;
  job_posting_url?: string | null;
  application_url?: string | null;
}

export interface SearchResponse {
  query: string;
  mode: string;
  total: number;
  limit: number;
  offset: number;
  results: JobSummary[];
}

export interface User {
  id: number;
  email: string;
  full_name?: string | null;
}

export interface UserPreference {
  id: number;
  user_id: number;
  preferred_roles: string[];
  preferred_skills: string[];
  preferred_location?: string | null;
  remote_preference?: string | null;
  experience_level?: string | null;
  updated_at: string;
}

export interface SavedJob {
  id: number;
  user_id: number;
  job_id: number;
  notes?: string | null;
  created_at: string;
  job?: JobSummary | null;
}

export interface SearchHistoryItem {
  id: number;
  query_text: string;
  filters_json: Record<string, unknown>;
  results_count: number;
  created_at: string;
}

export interface AgentChatResponse {
  reply: string;
  tool_calls_made: string[];
  recommended_jobs: JobSummary[];
  clarifying_questions: string[];
}
