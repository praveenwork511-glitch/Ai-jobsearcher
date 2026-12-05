"""Gemini AI Agent with function calling over trusted backend job-search tools."""

import logging
from typing import Any
from google import genai
from google.genai import types
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload
from app.core.config import get_settings
from app.models.job import Job, JobSkill
from app.models.user import User, UserPreference
from app.retrieval.search_service import search_jobs_in_db
from app.schemas.agent import AgentChatRequest, AgentChatResponse
from app.schemas.job import JobSummaryOut, SearchRequest

logger = logging.getLogger(__name__)

SYSTEM_INSTRUCTION = (
    "You are an AI Job Search Assistant. Help users find real jobs from the database "
    "using the provided tools: search_jobs, get_job, and save_preference. "
    "NEVER fabricate jobs, companies, salaries, or application URLs. "
    "Only cite jobs returned by search_jobs or get_job. "
    "If the user's request is ambiguous, ask 1-2 concise clarifying questions."
)


def run_gemini_agent(
    db: Session,
    current_user: User,
    req: AgentChatRequest,
) -> AgentChatResponse:
    settings = get_settings()
    if not settings.gemini_api_key:
        return AgentChatResponse(
            reply="Gemini API key is not configured. Please set GEMINI_API_KEY in your environment.",
            tool_calls_made=[],
            recommended_jobs=[],
        )

    recommended_jobs: list[JobSummaryOut] = []
    tool_calls_made: list[str] = []

    def search_jobs(
        query: str,
        location: str,
        skills: str,
        experience_level: str,
        employment_type: str,
        remote_preference: str,
        limit: int,
    ) -> dict[str, Any]:
        """Search jobs in the database using hybrid semantic + keyword + skill matching.
        Pass empty string '' for any unused text filter, and 5 for default limit.
        skills: comma-separated skill names (e.g. 'Python, FastAPI').
        """
        tool_calls_made.append("search_jobs")
        safe_remote = remote_preference if remote_preference in ("remote", "onsite", "any") else None
        safe_limit = max(1, min(int(limit), 20))
        skill_list = [s.strip() for s in skills.split(",") if s.strip()] if skills else []
        search_req = SearchRequest(
            query=query,
            location=location or None,
            skills=skill_list,
            experience_level=experience_level or None,
            employment_type=employment_type or None,
            remote_preference=safe_remote,
            mode="hybrid",
            limit=safe_limit,
            offset=0,
        )
        results, total = search_jobs_in_db(db, search_req)
        recommended_jobs.extend(results)
        return {
            "total_candidates": total,
            "jobs": [r.model_dump() for r in results],
        }

    def get_job(job_id: int) -> dict[str, Any]:
        """Get complete details for a specific job_id from the database."""
        tool_calls_made.append("get_job")
        job = (
            db.execute(
                select(Job)
                .options(
                    joinedload(Job.company),
                    joinedload(Job.skill_links).joinedload(JobSkill.skill),
                )
                .where(Job.job_id == int(job_id))
            )
            .unique()
            .scalar_one_or_none()
        )
        if not job:
            return {"error": f"Job {job_id} not found"}
        return {
            "job_id": job.job_id,
            "title": job.title,
            "company": job.company.name if job.company else None,
            "location": job.location,
            "work_type": job.formatted_work_type,
            "experience_level": job.formatted_experience_level,
            "remote_allowed": job.remote_allowed,
            "skills": [l.skill.skill_name for l in job.skill_links if l.skill],
            "description": job.description[:2000],
            "job_posting_url": job.job_posting_url,
            "application_url": job.application_url,
        }

    def save_preference(
        preferred_roles: str,
        preferred_skills: str,
        preferred_location: str,
        remote_preference: str,
        experience_level: str,
    ) -> dict[str, Any]:
        """Save the authenticated user's job search preferences (comma-separated roles/skills, or '' if unspecified)."""
        tool_calls_made.append("save_preference")
        pref = db.execute(
            select(UserPreference).where(UserPreference.user_id == current_user.id)
        ).scalar_one_or_none()
        if pref is None:
            pref = UserPreference(user_id=current_user.id)
            db.add(pref)
        if preferred_roles:
            pref.preferred_roles = [r.strip() for r in preferred_roles.split(",") if r.strip()]
        if preferred_skills:
            pref.preferred_skills = [s.strip() for s in preferred_skills.split(",") if s.strip()]
        if preferred_location:
            pref.preferred_location = preferred_location
        if remote_preference:
            pref.remote_preference = remote_preference
        if experience_level:
            pref.experience_level = experience_level
        db.commit()
        return {"status": "saved", "user_id": current_user.id}

    try:
        client = genai.Client(api_key=settings.gemini_api_key)
        contents = [
            types.Content(
                role="user" if m.role == "user" else "model",
                parts=[types.Part.from_text(text=m.content)],
            )
            for m in req.history
        ]
        contents.append(
            types.Content(role="user", parts=[types.Part.from_text(text=req.message)])
        )

        response = client.models.generate_content(
            model=settings.gemini_model,
            contents=contents,
            config=types.GenerateContentConfig(
                system_instruction=SYSTEM_INSTRUCTION,
                tools=[search_jobs, get_job, save_preference],
                temperature=0.2,
            ),
        )
        reply_text = response.text or "I found matching jobs based on your request."
    except Exception as exc:
        logger.exception("Gemini agent error: %s", exc)
        return AgentChatResponse(
            reply="I encountered an issue contacting the AI model. Please try again or use the search bar directly.",
            tool_calls_made=tool_calls_made,
            recommended_jobs=recommended_jobs,
        )

    # Deduplicate recommended jobs by job_id
    seen = set()
    unique_jobs = []
    for j in recommended_jobs:
        if j.job_id not in seen:
            seen.add(j.job_id)
            unique_jobs.append(j)

    return AgentChatResponse(
        reply=reply_text,
        tool_calls_made=tool_calls_made,
        recommended_jobs=unique_jobs,
    )
