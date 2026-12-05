import React, { useEffect, useState } from "react";
import { Link, Route, Routes, useNavigate, useParams } from "react-router-dom";
import {
  Bookmark,
  Bot,
  Briefcase,
  History,
  LogOut,
  MapPin,
  Search,
  Settings,
  Sparkles,
} from "lucide-react";
import { api } from "./services/api";
import type {
  JobDetail,
  JobSummary,
  SavedJob,
  SearchHistoryItem,
  User,
} from "./types";

function JobCard({
  job,
  onSave,
}: {
  job: JobSummary;
  onSave?: (jobId: number) => void;
}) {
  return (
    <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm transition hover:shadow-md">
      <div className="flex items-start justify-between gap-4">
        <div>
          <Link
            to={`/jobs/${job.job_id}`}
            className="text-lg font-semibold text-slate-900 hover:text-indigo-600"
          >
            {job.title}
          </Link>
          <p className="text-sm font-medium text-slate-600">
            {job.company?.name || "Company"}
          </p>
        </div>
        {job.relevance_score !== null && job.relevance_score !== undefined && (
          <span className="rounded-full bg-indigo-50 px-3 py-1 text-xs font-semibold text-indigo-700">
            Score: {(job.relevance_score * 100).toFixed(0)}%
          </span>
        )}
      </div>

      <div className="mt-3 flex flex-wrap gap-2 text-xs text-slate-600">
        <span className="inline-flex items-center gap-1 rounded bg-slate-100 px-2.5 py-1">
          <MapPin className="h-3.5 w-3.5" /> {job.location}
        </span>
        <span className="rounded bg-slate-100 px-2.5 py-1">
          {job.formatted_work_type}
        </span>
        <span className="rounded bg-slate-100 px-2.5 py-1">
          {job.formatted_experience_level}
        </span>
        {job.remote_allowed && (
          <span className="rounded bg-emerald-50 px-2.5 py-1 font-medium text-emerald-700">
            Remote
          </span>
        )}
      </div>

      {job.skills.length > 0 && (
        <div className="mt-3 flex flex-wrap gap-1.5">
          {job.skills.slice(0, 6).map((skill) => (
            <span
              key={skill}
              className="rounded-md bg-indigo-50/70 px-2 py-0.5 text-xs text-indigo-700"
            >
              {skill}
            </span>
          ))}
        </div>
      )}

      <div className="mt-4 flex items-center justify-between border-t border-slate-100 pt-3">
        <Link
          to={`/jobs/${job.job_id}`}
          className="text-sm font-medium text-indigo-600 hover:text-indigo-700"
        >
          View Details →
        </Link>
        {onSave && (
          <button
            onClick={() => onSave(job.job_id)}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50"
          >
            <Bookmark className="h-3.5 w-3.5" /> Save
          </button>
        )}
      </div>
    </div>
  );
}

function LandingPage() {
  return (
    <div className="mx-auto max-w-4xl py-16 text-center">
      <div className="inline-flex items-center gap-2 rounded-full bg-indigo-50 px-4 py-1.5 text-sm font-medium text-indigo-700">
        <Sparkles className="h-4 w-4" /> Semantic Search + Gemini Function Calling
      </div>
      <h1 className="mt-6 text-4xl font-bold tracking-tight text-slate-900 sm:text-5xl">
        AI Job Search Agent
      </h1>
      <p className="mt-4 text-lg text-slate-600">
        Discover real job postings using pgvector semantic similarity, hybrid
        keyword + skill ranking, and a grounded Gemini AI assistant.
      </p>
      <div className="mt-8 flex justify-center gap-4">
        <Link
          to="/search"
          className="rounded-xl bg-indigo-600 px-6 py-3 text-sm font-semibold text-white shadow-sm hover:bg-indigo-700"
        >
          Search Jobs
        </Link>
        <Link
          to="/assistant"
          className="rounded-xl border border-slate-300 bg-white px-6 py-3 text-sm font-semibold text-slate-700 hover:bg-slate-50"
        >
          Ask AI Assistant
        </Link>
      </div>
    </div>
  );
}

function SearchDashboardPage({ user }: { user: User | null }) {
  const [query, setQuery] = useState("Python backend developer FastAPI PostgreSQL");
  const [location, setLocation] = useState("");
  const [experienceLevel, setExperienceLevel] = useState("");
  const [remotePref, setRemotePref] = useState<"any" | "remote" | "onsite">("any");
  const [mode, setMode] = useState<"hybrid" | "semantic" | "keyword">("hybrid");
  const [results, setResults] = useState<JobSummary[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  const runSearch = async (e?: React.FormEvent) => {
    if (e) e.preventDefault();
    setLoading(true);
    setError("");
    setNotice("");
    try {
      const data = await api.searchJobs({
        query,
        location: location || undefined,
        experience_level: experienceLevel || undefined,
        remote_preference: remotePref,
        mode,
        limit: 15,
      });
      setResults(data.results);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Search failed");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    runSearch();
  }, []);

  const handleSave = async (jobId: number) => {
    if (!user) {
      setNotice("Please sign in to save jobs.");
      return;
    }
    try {
      await api.saveJob(jobId);
      setNotice(`Saved job #${jobId}`);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Failed to save job");
    }
  };

  return (
    <div className="space-y-6">
      <form
        onSubmit={runSearch}
        className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm"
      >
        <div className="grid gap-4 md:grid-cols-4">
          <div className="md:col-span-2">
            <label className="mb-1 block text-xs font-medium text-slate-600">
              Natural-Language Query
            </label>
            <input
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="e.g., Remote Python backend internship"
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none"
            />
          </div>
          <div>
            <label className="mb-1 block text-xs font-medium text-slate-600">
              Location
            </label>
            <input
              value={location}
              onChange={(e) => setLocation(e.target.value)}
              placeholder="e.g., New York, Remote"
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none"
            />
          </div>
          <div>
            <label className="mb-1 block text-xs font-medium text-slate-600">
              Retrieval Mode
            </label>
            <select
              value={mode}
              onChange={(e) => setMode(e.target.value as "hybrid" | "semantic" | "keyword")}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            >
              <option value="hybrid">Hybrid (Recommended)</option>
              <option value="semantic">Semantic (pgvector)</option>
              <option value="keyword">Keyword</option>
            </select>
          </div>
        </div>

        <div className="mt-4 flex flex-wrap items-center gap-4">
          <select
            value={experienceLevel}
            onChange={(e) => setExperienceLevel(e.target.value)}
            className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
          >
            <option value="">All Experience Levels</option>
            <option value="Internship">Internship</option>
            <option value="Entry level">Entry level</option>
            <option value="Associate">Associate</option>
            <option value="Mid-Senior level">Mid-Senior level</option>
          </select>

          <select
            value={remotePref}
            onChange={(e) => setRemotePref(e.target.value as "any" | "remote" | "onsite")}
            className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
          >
            <option value="any">Remote & On-site</option>
            <option value="remote">Remote Only</option>
            <option value="onsite">On-site Only</option>
          </select>

          <button
            type="submit"
            disabled={loading}
            className="ml-auto inline-flex items-center gap-2 rounded-lg bg-indigo-600 px-5 py-2 text-sm font-semibold text-white hover:bg-indigo-700 disabled:opacity-50"
          >
            <Search className="h-4 w-4" />
            {loading ? "Searching..." : "Search"}
          </button>
        </div>
      </form>

      {error && (
        <div className="rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-700">
          {error}
        </div>
      )}
      {notice && (
        <div className="rounded-lg border border-emerald-200 bg-emerald-50 p-3 text-sm text-emerald-700">
          {notice}
        </div>
      )}

      {!loading && results.length === 0 ? (
        <div className="rounded-xl border border-dashed border-slate-300 bg-white p-10 text-center text-sm text-slate-500">
          No matching jobs found. Try broadening your query or filters.
        </div>
      ) : (
        <div className="grid gap-4 md:grid-cols-2">
          {results.map((job) => (
            <JobCard key={job.job_id} job={job} onSave={handleSave} />
          ))}
        </div>
      )}
    </div>
  );
}

function JobDetailPage() {
  const { jobId } = useParams();
  const [job, setJob] = useState<JobDetail | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    if (!jobId) return;
    api
      .getJob(Number(jobId))
      .then(setJob)
      .catch((err) => setError(err.message));
  }, [jobId]);

  if (error) {
    return <div className="rounded-lg bg-red-50 p-4 text-sm text-red-700">{error}</div>;
  }
  if (!job) {
    return <div className="p-8 text-sm text-slate-500">Loading job details...</div>;
  }

  return (
    <div className="mx-auto max-w-3xl rounded-2xl border border-slate-200 bg-white p-8 shadow-sm">
      <h1 className="text-2xl font-bold text-slate-900">{job.title}</h1>
      <p className="mt-1 text-base font-medium text-indigo-600">
        {job.company?.name || "Company"} · {job.location}
      </p>
      <div className="mt-4 flex flex-wrap gap-2 text-xs">
        <span className="rounded bg-slate-100 px-3 py-1">{job.formatted_work_type}</span>
        <span className="rounded bg-slate-100 px-3 py-1">
          {job.formatted_experience_level}
        </span>
        {job.remote_allowed && (
          <span className="rounded bg-emerald-50 px-3 py-1 font-medium text-emerald-700">
            Remote Allowed
          </span>
        )}
      </div>
      <div className="mt-6 whitespace-pre-wrap text-sm leading-relaxed text-slate-700">
        {job.description}
      </div>
      {(job.application_url || job.job_posting_url) && (
        <div className="mt-6 border-t border-slate-100 pt-4">
          <a
            href={job.application_url || job.job_posting_url || "#"}
            target="_blank"
            rel="noreferrer"
            className="inline-block rounded-lg bg-indigo-600 px-5 py-2.5 text-sm font-semibold text-white hover:bg-indigo-700"
          >
            Apply on External Site →
          </a>
        </div>
      )}
    </div>
  );
}

function AssistantPage({ user }: { user: User | null }) {
  const [input, setInput] = useState("");
  const [messages, setMessages] = useState<
    { role: "user" | "assistant"; content: string; jobs?: JobSummary[] }[]
  >([]);
  const [loading, setLoading] = useState(false);

  const send = async (text: string) => {
    if (!text.trim() || !user) return;
    const nextHistory = messages.map((m) => ({ role: m.role, content: m.content }));
    setMessages((prev) => [...prev, { role: "user", content: text }]);
    setInput("");
    setLoading(true);
    try {
      const resp = await api.agentChat(text, nextHistory);
      setMessages((prev) => [
        ...prev,
        { role: "assistant", content: resp.reply, jobs: resp.recommended_jobs },
      ]);
    } catch (err: unknown) {
      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          content: err instanceof Error ? err.message : "Agent request failed",
        },
      ]);
    } finally {
      setLoading(false);
    }
  };

  if (!user) {
    return (
      <div className="rounded-xl border border-slate-200 bg-white p-8 text-center text-sm text-slate-600">
        Please sign in to chat with the Gemini AI Job Assistant.
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-3xl space-y-4">
      <div className="flex flex-wrap gap-2">
        {[
          "Find remote software engineering internships",
          "Find Python backend jobs with PostgreSQL",
          "Save my preference for remote entry-level backend roles",
        ].map((prompt) => (
          <button
            key={prompt}
            onClick={() => send(prompt)}
            className="rounded-full border border-slate-200 bg-white px-3 py-1.5 text-xs text-slate-700 hover:bg-slate-50"
          >
            {prompt}
          </button>
        ))}
      </div>

      <div className="min-h-[360px] space-y-4 rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
        {messages.length === 0 && (
          <p className="text-sm text-slate-400">
            Ask me to search jobs, inspect a specific posting, or save your preferences.
          </p>
        )}
        {messages.map((m, idx) => (
          <div key={idx} className="space-y-2">
            <div
              className={`rounded-xl p-3 text-sm ${
                m.role === "user"
                  ? "ml-auto max-w-lg bg-indigo-600 text-white"
                  : "bg-slate-100 text-slate-800"
              }`}
            >
              {m.content}
            </div>
            {m.jobs && m.jobs.length > 0 && (
              <div className="grid gap-3 md:grid-cols-2">
                {m.jobs.map((j) => (
                  <JobCard key={j.job_id} job={j} />
                ))}
              </div>
            )}
          </div>
        ))}
        {loading && <p className="text-xs text-slate-400">Thinking...</p>}
      </div>

      <form
        onSubmit={(e) => {
          e.preventDefault();
          send(input);
        }}
        className="flex gap-2"
      >
        <input
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Ask the AI Job Assistant..."
          className="flex-1 rounded-xl border border-slate-300 bg-white px-4 py-2.5 text-sm focus:border-indigo-500 focus:outline-none"
        />
        <button
          type="submit"
          disabled={loading}
          className="rounded-xl bg-indigo-600 px-5 py-2.5 text-sm font-semibold text-white hover:bg-indigo-700"
        >
          Send
        </button>
      </form>
    </div>
  );
}

function PreferencesPage({ user }: { user: User | null }) {
  const [roles, setRoles] = useState("");
  const [skills, setSkills] = useState("");
  const [location, setLocation] = useState("");
  const [remotePref, setRemotePref] = useState("remote");
  const [expLevel, setExpLevel] = useState("Entry level");
  const [msg, setMsg] = useState("");

  useEffect(() => {
    if (!user) return;
    api
      .getPreferences(user.id)
      .then((p) => {
        setRoles(p.preferred_roles.join(", "));
        setSkills(p.preferred_skills.join(", "));
        setLocation(p.preferred_location || "");
        setRemotePref(p.remote_preference || "remote");
        setExpLevel(p.experience_level || "Entry level");
      })
      .catch(() => {});
  }, [user]);

  if (!user) {
    return <div className="p-6 text-sm text-slate-600">Sign in to manage preferences.</div>;
  }

  const save = async (e: React.FormEvent) => {
    e.preventDefault();
    await api.savePreferences({
      preferred_roles: roles.split(",").map((s) => s.trim()).filter(Boolean),
      preferred_skills: skills.split(",").map((s) => s.trim()).filter(Boolean),
      preferred_location: location || undefined,
      remote_preference: remotePref,
      experience_level: expLevel,
    });
    setMsg("Preferences saved.");
  };

  return (
    <form onSubmit={save} className="mx-auto max-w-xl space-y-4 rounded-2xl border bg-white p-6">
      <h2 className="text-lg font-semibold">Job Preferences</h2>
      <input
        value={roles}
        onChange={(e) => setRoles(e.target.value)}
        placeholder="Preferred roles (comma-separated)"
        className="w-full rounded-lg border px-3 py-2 text-sm"
      />
      <input
        value={skills}
        onChange={(e) => setSkills(e.target.value)}
        placeholder="Preferred skills (comma-separated)"
        className="w-full rounded-lg border px-3 py-2 text-sm"
      />
      <input
        value={location}
        onChange={(e) => setLocation(e.target.value)}
        placeholder="Preferred location"
        className="w-full rounded-lg border px-3 py-2 text-sm"
      />
      <button className="rounded-lg bg-indigo-600 px-4 py-2 text-sm font-semibold text-white">
        Save Preferences
      </button>
      {msg && <p className="text-sm text-emerald-600">{msg}</p>}
    </form>
  );
}

function SavedJobsPage({ user }: { user: User | null }) {
  const [items, setItems] = useState<SavedJob[]>([]);
  useEffect(() => {
    if (user) api.getSavedJobs(user.id).then(setItems).catch(() => {});
  }, [user]);
  if (!user) return <div className="p-6 text-sm text-slate-600">Sign in to view saved jobs.</div>;
  return (
    <div className="grid gap-4 md:grid-cols-2">
      {items.map((item) =>
        item.job ? <JobCard key={item.id} job={item.job} /> : null
      )}
    </div>
  );
}

function HistoryPage({ user }: { user: User | null }) {
  const [items, setItems] = useState<SearchHistoryItem[]>([]);
  useEffect(() => {
    if (user) api.getSearchHistory(user.id).then(setItems).catch(() => {});
  }, [user]);
  if (!user) return <div className="p-6 text-sm text-slate-600">Sign in to view history.</div>;
  return (
    <div className="space-y-3">
      {items.map((h) => (
        <div key={h.id} className="rounded-xl border bg-white p-4 text-sm">
          <p className="font-medium text-slate-900">{h.query_text}</p>
          <p className="text-xs text-slate-500">
            {h.results_count} results · {new Date(h.created_at).toLocaleString()}
          </p>
        </div>
      ))}
    </div>
  );
}

export default function App() {
  const [user, setUser] = useState<User | null>(null);
  const [authModal, setAuthModal] = useState<"login" | "register" | null>(null);
  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [authLoading, setAuthLoading] = useState(false);
  const [authError, setAuthError] = useState("");
  const navigate = useNavigate();

  useEffect(() => {
    if (localStorage.getItem("access_token")) {
      api.me().then(setUser).catch(() => localStorage.removeItem("access_token"));
    }
  }, []);

  const openAuthModal = (mode: "login" | "register") => {
    setAuthError("");
    setAuthModal(mode);
  };

  const handleAuth = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!authModal) return;
    setAuthError("");
    setAuthLoading(true);
    try {
      const res =
        authModal === "register"
          ? await api.register(email.trim(), password, fullName.trim() || undefined)
          : await api.login(email.trim(), password);
      localStorage.setItem("access_token", res.access_token);
      setUser(res.user);
      setAuthModal(null);
      setEmail("");
      setPassword("");
      setFullName("");
      navigate("/search");
    } catch (err: unknown) {
      setAuthError(err instanceof Error ? err.message : "Authentication failed");
    } finally {
      setAuthLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-slate-50">
      <header className="border-b border-slate-200 bg-white">
        <div className="mx-auto flex max-w-6xl items-center justify-between px-4 py-3">
          <Link to="/" className="flex items-center gap-2 font-bold text-slate-900">
            <Briefcase className="h-5 w-5 text-indigo-600" />
            AI Job Search
          </Link>
          <nav className="flex items-center gap-4 text-sm font-medium text-slate-600">
            <Link to="/search" className="hover:text-indigo-600">Search</Link>
            <Link to="/assistant" className="inline-flex items-center gap-1 hover:text-indigo-600">
              <Bot className="h-4 w-4" /> Assistant
            </Link>
            <Link to="/saved" className="inline-flex items-center gap-1 hover:text-indigo-600">
              <Bookmark className="h-4 w-4" /> Saved
            </Link>
            <Link to="/preferences" className="inline-flex items-center gap-1 hover:text-indigo-600">
              <Settings className="h-4 w-4" /> Preferences
            </Link>
            <Link to="/history" className="inline-flex items-center gap-1 hover:text-indigo-600">
              <History className="h-4 w-4" /> History
            </Link>
          </nav>
          <div>
            {user ? (
              <div className="flex items-center gap-3 text-sm">
                <span className="text-slate-700">{user.full_name || user.email}</span>
                <button
                  onClick={() => {
                    localStorage.removeItem("access_token");
                    setUser(null);
                  }}
                  className="text-slate-500 hover:text-red-600"
                  title="Sign out"
                >
                  <LogOut className="h-4 w-4" />
                </button>
              </div>
            ) : (
              <div className="flex items-center gap-2">
                <button
                  onClick={() => openAuthModal("login")}
                  className="rounded-lg bg-indigo-600 px-3.5 py-1.5 text-xs font-semibold text-white hover:bg-indigo-700"
                >
                  Login
                </button>
                <button
                  onClick={() => openAuthModal("register")}
                  className="rounded-lg border border-slate-300 bg-white px-3.5 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-50"
                >
                  Register
                </button>
              </div>
            )}
          </div>
        </div>
      </header>

      {authModal && (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 p-4 backdrop-blur-sm"
          onClick={() => setAuthModal(null)}
        >
          <div
            className="w-full max-w-md rounded-2xl border border-slate-200 bg-white p-6 shadow-xl"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="flex items-center justify-between">
              <h2 className="text-xl font-bold text-slate-900">
                {authModal === "login" ? "Welcome back" : "Create your account"}
              </h2>
              <button
                onClick={() => setAuthModal(null)}
                className="rounded-lg px-2 py-1 text-sm text-slate-400 hover:bg-slate-100 hover:text-slate-600"
              >
                ✕
              </button>
            </div>
            <p className="mt-1 text-xs text-slate-500">
              {authModal === "login"
                ? "Sign in to access your saved jobs, preferences, and AI Assistant."
                : "Register to save jobs, set preferences, and chat with Gemini."}
            </p>

            <form onSubmit={handleAuth} className="mt-5 space-y-4">
              {authModal === "register" && (
                <div>
                  <label className="mb-1 block text-xs font-medium text-slate-700">
                    Full Name
                  </label>
                  <input
                    type="text"
                    value={fullName}
                    onChange={(e) => setFullName(e.target.value)}
                    placeholder="Praveen Kumar"
                    className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none"
                  />
                </div>
              )}

              <div>
                <label className="mb-1 block text-xs font-medium text-slate-700">
                  Email Address
                </label>
                <input
                  type="email"
                  required
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="you@example.com"
                  className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none"
                />
              </div>

              <div>
                <label className="mb-1 block text-xs font-medium text-slate-700">
                  Password {authModal === "register" && "(min 8 characters)"}
                </label>
                <input
                  type="password"
                  required
                  minLength={authModal === "register" ? 8 : 1}
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="••••••••"
                  className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none"
                />
              </div>

              {authError && (
                <div className="rounded-lg border border-red-200 bg-red-50 p-2.5 text-xs text-red-700">
                  {authError}
                </div>
              )}

              <button
                type="submit"
                disabled={authLoading}
                className="w-full rounded-lg bg-indigo-600 py-2.5 text-sm font-semibold text-white hover:bg-indigo-700 disabled:opacity-50"
              >
                {authLoading
                  ? "Please wait..."
                  : authModal === "login"
                  ? "Sign In"
                  : "Create Account"}
              </button>
            </form>

            <div className="mt-4 text-center text-xs text-slate-500">
              {authModal === "login" ? (
                <>
                  Don&apos;t have an account?{" "}
                  <button
                    type="button"
                    onClick={() => openAuthModal("register")}
                    className="font-semibold text-indigo-600 hover:underline"
                  >
                    Register
                  </button>
                </>
              ) : (
                <>
                  Already have an account?{" "}
                  <button
                    type="button"
                    onClick={() => openAuthModal("login")}
                    className="font-semibold text-indigo-600 hover:underline"
                  >
                    Login
                  </button>
                </>
              )}
            </div>
          </div>
        </div>
      )}

      <main className="mx-auto max-w-6xl px-4 py-8">
        <Routes>
          <Route path="/" element={<LandingPage />} />
          <Route path="/search" element={<SearchDashboardPage user={user} />} />
          <Route path="/jobs/:jobId" element={<JobDetailPage />} />
          <Route path="/assistant" element={<AssistantPage user={user} />} />
          <Route path="/preferences" element={<PreferencesPage user={user} />} />
          <Route path="/saved" element={<SavedJobsPage user={user} />} />
          <Route path="/history" element={<HistoryPage user={user} />} />
        </Routes>
      </main>
    </div>
  );
}
