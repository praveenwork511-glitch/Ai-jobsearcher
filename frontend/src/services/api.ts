import type {
  AgentChatResponse,
  JobDetail,
  JobSummary,
  SavedJob,
  SearchHistoryItem,
  SearchResponse,
  User,
  UserPreference,
} from "../types";

const API_BASE = import.meta.env.VITE_API_URL || "http://localhost:8000";

function getToken(): string | null {
  return localStorage.getItem("access_token");
}

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const token = getToken();
  const headers: Record<string, string> = {
    "Content-Type": "application/json",
    ...(options.headers as Record<string, string>),
  };
  if (token) {
    headers["Authorization"] = `Bearer ${token}`;
  }
  const res = await fetch(`${API_BASE}${path}`, { ...options, headers });
  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    throw new Error(body.detail || `Request failed (${res.status})`);
  }
  if (res.status === 204) {
    return undefined as T;
  }
  return res.json();
}

export const api = {
  register: (email: string, password: string, full_name?: string) =>
    request<{ access_token: string; user: User }>("/auth/register", {
      method: "POST",
      body: JSON.stringify({ email, password, full_name }),
    }),
  login: (email: string, password: string) =>
    request<{ access_token: string; user: User }>("/auth/login", {
      method: "POST",
      body: JSON.stringify({ email, password }),
    }),
  me: () => request<User>("/auth/me"),
  listJobs: (params = "") => request<JobSummary[]>(`/jobs${params}`),
  getJob: (jobId: number) => request<JobDetail>(`/jobs/${jobId}`),
  searchJobs: (payload: {
    query: string;
    location?: string;
    skills?: string[];
    experience_level?: string;
    employment_type?: string;
    remote_preference?: "remote" | "onsite" | "any";
    mode?: "hybrid" | "semantic" | "keyword";
    limit?: number;
    offset?: number;
  }) =>
    request<SearchResponse>("/search", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  agentChat: (message: string, history: { role: "user" | "assistant"; content: string }[]) =>
    request<AgentChatResponse>("/agent/chat", {
      method: "POST",
      body: JSON.stringify({ message, history }),
    }),
  getPreferences: (userId: number) => request<UserPreference>(`/preferences/${userId}`),
  savePreferences: (payload: {
    preferred_roles: string[];
    preferred_skills: string[];
    preferred_location?: string;
    remote_preference?: string;
    experience_level?: string;
  }) =>
    request<UserPreference>("/preferences", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  getSavedJobs: (userId: number) => request<SavedJob[]>(`/saved-jobs/${userId}`),
  saveJob: (job_id: number, notes?: string) =>
    request<SavedJob>("/saved-jobs", {
      method: "POST",
      body: JSON.stringify({ job_id, notes }),
    }),
  deleteSavedJob: (userId: number, jobId: number) =>
    request<void>(`/saved-jobs/${userId}/${jobId}`, { method: "DELETE" }),
  getSearchHistory: (userId: number) =>
    request<SearchHistoryItem[]>(`/search-history/${userId}`),
};
