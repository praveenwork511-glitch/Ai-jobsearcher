"""Semantic, keyword, and hybrid job search engine backed by pgvector."""

import logging
import os
import re
from functools import lru_cache
import httpx
from sqlalchemy import and_, or_, select
from sqlalchemy.orm import Session, joinedload
from app.core.config import get_settings
from app.models.job import Job, JobSkill, Skill
from app.schemas.job import CompanyOut, JobSummaryOut, SearchRequest

logger = logging.getLogger(__name__)

SEMANTIC_WEIGHT = 0.55
KEYWORD_WEIGHT = 0.25
SKILL_WEIGHT = 0.20


@lru_cache(maxsize=1)
def get_embedding_model():
    from sentence_transformers import SentenceTransformer

    settings = get_settings()
    return SentenceTransformer(settings.embedding_model_name)


def encode_query(text: str) -> list[float] | None:
    """Encode query using HuggingFace Inference API in production (low RAM) or local model."""
    settings = get_settings()
    if settings.environment == "production" or os.getenv("RENDER"):
        hf_url = "https://router.huggingface.co/hf-inference/models/sentence-transformers/all-MiniLM-L6-v2/pipeline/feature-extraction"
        headers = {}
        hf_token = os.getenv("HF_API_TOKEN")
        if hf_token:
            headers["Authorization"] = f"Bearer {hf_token}"
        try:
            resp = httpx.post(hf_url, json={"inputs": text}, headers=headers, timeout=10.0)
            if resp.status_code == 200:
                vec = resp.json()
                if isinstance(vec, list) and len(vec) == settings.embedding_dim:
                    return [float(x) for x in vec]
        except Exception as exc:
            logger.warning("HF Inference API failed, falling back to keyword: %s", exc)
        return None

    model = get_embedding_model()
    vec = model.encode([text], normalize_embeddings=True, show_progress_bar=False)[0]
    return vec.tolist()


def _tokenize(text: str) -> list[str]:
    return [t for t in re.findall(r"[a-z0-9\+\#\.]+", text.lower()) if len(t) >= 2]


def _min_max_normalize(values: list[float]) -> list[float]:
    if not values:
        return []
    lo, hi = min(values), max(values)
    if hi - lo < 1e-9:
        return [1.0 if hi > 0 else 0.0 for _ in values]
    return [(v - lo) / (hi - lo) for v in values]


def _apply_filters(stmt, req: SearchRequest):
    conditions = []
    if req.location:
        conditions.append(Job.location.ilike(f"%{req.location.strip()}%"))
    if req.experience_level:
        conditions.append(Job.formatted_experience_level.ilike(f"%{req.experience_level.strip()}%"))
    if req.employment_type:
        conditions.append(Job.formatted_work_type.ilike(f"%{req.employment_type.strip()}%"))
    if req.remote_preference == "remote":
        conditions.append(Job.remote_allowed.is_(True))
    elif req.remote_preference == "onsite":
        conditions.append(Job.remote_allowed.is_(False))
    if conditions:
        stmt = stmt.where(and_(*conditions))
    return stmt


def _job_to_summary(
    job: Job,
    relevance_score: float | None = None,
    semantic_score: float | None = None,
    keyword_score: float | None = None,
    skill_match_score: float | None = None,
) -> JobSummaryOut:
    skills = [link.skill.skill_name for link in job.skill_links if link.skill]
    return JobSummaryOut(
        job_id=job.job_id,
        title=job.title,
        location=job.location,
        formatted_work_type=job.formatted_work_type,
        formatted_experience_level=job.formatted_experience_level,
        remote_allowed=job.remote_allowed,
        normalized_salary=job.normalized_salary,
        currency=job.currency,
        company=CompanyOut.model_validate(job.company) if job.company else None,
        skills=skills,
        relevance_score=round(relevance_score, 4) if relevance_score is not None else None,
        semantic_score=round(semantic_score, 4) if semantic_score is not None else None,
        keyword_score=round(keyword_score, 4) if keyword_score is not None else None,
        skill_match_score=round(skill_match_score, 4) if skill_match_score is not None else None,
    )


def search_jobs_in_db(db: Session, req: SearchRequest) -> tuple[list[JobSummaryOut], int]:
    """Execute keyword, semantic, or hybrid search and return (results, total_candidates)."""
    candidate_pool_size = max(req.limit + req.offset, 50)
    query_tokens = _tokenize(req.query)
    requested_skills = {s.strip().lower() for s in req.skills if s.strip()}

    base_stmt = (
        select(Job)
        .options(
            joinedload(Job.company),
            joinedload(Job.skill_links).joinedload(JobSkill.skill),
        )
    )
    base_stmt = _apply_filters(base_stmt, req)

    effective_mode = req.mode
    query_vec = None
    if effective_mode != "keyword":
        query_vec = encode_query(req.query)
        if query_vec is None:
            effective_mode = "keyword"

    if effective_mode == "keyword":
        if query_tokens:
            kw_clauses = [
                or_(Job.title.ilike(f"%{tok}%"), Job.description.ilike(f"%{tok}%"))
                for tok in query_tokens[:8]
            ]
            base_stmt = base_stmt.where(or_(*kw_clauses))
        jobs = db.execute(base_stmt.limit(candidate_pool_size)).unique().scalars().all()
        raw_sem = [0.0] * len(jobs)
    else:
        distance_expr = Job.embedding.cosine_distance(query_vec)
        stmt = (
            base_stmt.where(Job.embedding.is_not(None))
            .add_columns((1.0 - distance_expr).label("sim"))
            .order_by(distance_expr.asc())
            .limit(candidate_pool_size)
        )
        rows = db.execute(stmt).unique().all()
        jobs = [r[0] for r in rows]
        raw_sem = [max(0.0, float(r[1])) for r in rows]

    if not jobs:
        return [], 0

    raw_kw: list[float] = []
    raw_skill: list[float] = []

    for job in jobs:
        haystack = f"{job.title} {job.description}".lower()
        if query_tokens:
            hits = sum(1 for tok in query_tokens if tok in haystack)
            raw_kw.append(hits / len(query_tokens))
        else:
            raw_kw.append(0.0)

        job_skill_names = {
            link.skill.skill_name.lower() for link in job.skill_links if link.skill
        }
        if requested_skills:
            overlap = sum(
                1
                for rs in requested_skills
                if any(rs in js for js in job_skill_names) or rs in haystack
            )
            raw_skill.append(overlap / len(requested_skills))
        else:
            raw_skill.append(0.0)

    norm_sem = _min_max_normalize(raw_sem) if req.mode != "keyword" else [0.0] * len(jobs)
    norm_kw = _min_max_normalize(raw_kw)
    norm_skill = _min_max_normalize(raw_skill) if requested_skills else [0.0] * len(jobs)

    scored = []
    for idx, job in enumerate(jobs):
        if req.mode == "semantic":
            final_score = norm_sem[idx]
        elif req.mode == "keyword":
            final_score = norm_kw[idx]
        else:
            final_score = (
                SEMANTIC_WEIGHT * norm_sem[idx]
                + KEYWORD_WEIGHT * norm_kw[idx]
                + SKILL_WEIGHT * norm_skill[idx]
            )
        scored.append(
            (
                final_score,
                _job_to_summary(
                    job,
                    relevance_score=final_score,
                    semantic_score=norm_sem[idx],
                    keyword_score=norm_kw[idx],
                    skill_match_score=norm_skill[idx],
                ),
            )
        )

    scored.sort(key=lambda item: item[0], reverse=True)
    total = len(scored)
    paged = [item[1] for item in scored[req.offset : req.offset + req.limit]]
    return paged, total
