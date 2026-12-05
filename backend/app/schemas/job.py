"""Pydantic schemas for jobs, search, preferences, saved jobs, and history."""

from datetime import datetime
from typing import Literal
from pydantic import BaseModel, Field


class CompanyOut(BaseModel):
    company_id: int
    name: str
    description: str | None = None
    company_size: float | None = None
    country: str | None = None
    state: str | None = None
    city: str | None = None
    url: str | None = None

    model_config = {"from_attributes": True}


class JobSummaryOut(BaseModel):
    job_id: int
    title: str
    location: str
    formatted_work_type: str
    formatted_experience_level: str
    remote_allowed: bool
    normalized_salary: float | None = None
    currency: str | None = None
    company: CompanyOut | None = None
    skills: list[str] = Field(default_factory=list)
    relevance_score: float | None = None
    semantic_score: float | None = None
    keyword_score: float | None = None
    skill_match_score: float | None = None


class JobDetailOut(JobSummaryOut):
    description: str
    min_salary: float | None = None
    med_salary: float | None = None
    max_salary: float | None = None
    pay_period: str | None = None
    job_posting_url: str | None = None
    application_url: str | None = None


class SearchRequest(BaseModel):
    query: str = Field(..., min_length=1, max_length=500)
    location: str | None = None
    skills: list[str] = Field(default_factory=list)
    experience_level: str | None = None
    employment_type: str | None = None
    remote_preference: Literal["remote", "onsite", "any"] | None = None
    mode: Literal["hybrid", "semantic", "keyword"] = "hybrid"
    limit: int = Field(default=10, ge=1, le=50)
    offset: int = Field(default=0, ge=0)


class SearchResponse(BaseModel):
    query: str
    mode: str
    total: int
    limit: int
    offset: int
    results: list[JobSummaryOut]


class UserPreferenceIn(BaseModel):
    preferred_roles: list[str] = Field(default_factory=list)
    preferred_skills: list[str] = Field(default_factory=list)
    preferred_location: str | None = None
    remote_preference: str | None = None
    experience_level: str | None = None


class UserPreferenceOut(UserPreferenceIn):
    id: int
    user_id: int
    updated_at: datetime

    model_config = {"from_attributes": True}


class SavedJobIn(BaseModel):
    job_id: int
    notes: str | None = None


class SavedJobOut(BaseModel):
    id: int
    user_id: int
    job_id: int
    notes: str | None = None
    created_at: datetime
    job: JobSummaryOut | None = None

    model_config = {"from_attributes": True}


class SearchHistoryOut(BaseModel):
    id: int
    query_text: str
    filters_json: dict
    results_count: int
    created_at: datetime

    model_config = {"from_attributes": True}
