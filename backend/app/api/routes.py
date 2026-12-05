"""FastAPI REST API routes for auth, jobs, search, agent, preferences, and saved jobs."""

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import and_, select, text
from sqlalchemy.orm import Session, joinedload
from app.agents.gemini_agent import run_gemini_agent
from app.core.security import (
    create_access_token,
    get_current_user,
    hash_password,
    verify_password,
)
from app.database.session import get_db
from app.models.job import Job, JobSkill, SavedJob, SearchHistory
from app.models.user import User, UserPreference
from app.retrieval.search_service import _job_to_summary, search_jobs_in_db
from app.schemas.agent import AgentChatRequest, AgentChatResponse
from app.schemas.auth import TokenOut, UserLoginIn, UserOut, UserRegisterIn
from app.schemas.job import (
    CompanyOut,
    JobDetailOut,
    JobSummaryOut,
    SavedJobIn,
    SavedJobOut,
    SearchHistoryOut,
    SearchRequest,
    SearchResponse,
    UserPreferenceIn,
    UserPreferenceOut,
)

router = APIRouter()


def _ensure_owner(user_id: int, current_user: User) -> None:
    if user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to access another user's resources",
        )


@router.get("/health", tags=["System"])
def health_check(db: Session = Depends(get_db)) -> dict:
    db.execute(text("SELECT 1"))
    return {"status": "ok", "database": "connected"}


@router.post("/auth/register", response_model=TokenOut, status_code=status.HTTP_201_CREATED, tags=["Auth"])
def register(payload: UserRegisterIn, db: Session = Depends(get_db)) -> TokenOut:
    existing = db.execute(select(User).where(User.email == payload.email)).scalar_one_or_none()
    if existing:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Email already registered")
    user = User(
        email=payload.email,
        hashed_password=hash_password(payload.password),
        full_name=payload.full_name,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    token = create_access_token(user.id, user.email)
    return TokenOut(access_token=token, user=UserOut.model_validate(user))


@router.post("/auth/login", response_model=TokenOut, tags=["Auth"])
def login(payload: UserLoginIn, db: Session = Depends(get_db)) -> TokenOut:
    user = db.execute(select(User).where(User.email == payload.email)).scalar_one_or_none()
    if not user or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password")
    token = create_access_token(user.id, user.email)
    return TokenOut(access_token=token, user=UserOut.model_validate(user))


@router.get("/auth/me", response_model=UserOut, tags=["Auth"])
def get_me(current_user: User = Depends(get_current_user)) -> UserOut:
    return UserOut.model_validate(current_user)


@router.get("/jobs", response_model=list[JobSummaryOut], tags=["Jobs"])
def list_jobs(
    location: str | None = None,
    experience_level: str | None = None,
    employment_type: str | None = None,
    remote_only: bool = False,
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
) -> list[JobSummaryOut]:
    stmt = select(Job).options(
        joinedload(Job.company),
        joinedload(Job.skill_links).joinedload(JobSkill.skill),
    )
    conditions = []
    if location:
        conditions.append(Job.location.ilike(f"%{location}%"))
    if experience_level:
        conditions.append(Job.formatted_experience_level.ilike(f"%{experience_level}%"))
    if employment_type:
        conditions.append(Job.formatted_work_type.ilike(f"%{employment_type}%"))
    if remote_only:
        conditions.append(Job.remote_allowed.is_(True))
    if conditions:
        stmt = stmt.where(and_(*conditions))
    jobs = db.execute(stmt.order_by(Job.job_id.desc()).offset(offset).limit(limit)).unique().scalars().all()
    return [_job_to_summary(j) for j in jobs]


@router.get("/jobs/{job_id}", response_model=JobDetailOut, tags=["Jobs"])
def get_job_detail(job_id: int, db: Session = Depends(get_db)) -> JobDetailOut:
    job = (
        db.execute(
            select(Job)
            .options(
                joinedload(Job.company),
                joinedload(Job.skill_links).joinedload(JobSkill.skill),
            )
            .where(Job.job_id == job_id)
        )
        .unique()
        .scalar_one_or_none()
    )
    if not job:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job not found")
    return JobDetailOut(
        job_id=job.job_id,
        title=job.title,
        location=job.location,
        formatted_work_type=job.formatted_work_type,
        formatted_experience_level=job.formatted_experience_level,
        remote_allowed=job.remote_allowed,
        normalized_salary=job.normalized_salary,
        currency=job.currency,
        company=CompanyOut.model_validate(job.company) if job.company else None,
        skills=[l.skill.skill_name for l in job.skill_links if l.skill],
        description=job.description,
        min_salary=job.min_salary,
        med_salary=job.med_salary,
        max_salary=job.max_salary,
        pay_period=job.pay_period,
        job_posting_url=job.job_posting_url,
        application_url=job.application_url,
    )


@router.post("/search", response_model=SearchResponse, tags=["Search"])
def search_jobs(
    payload: SearchRequest,
    db: Session = Depends(get_db),
) -> SearchResponse:
    results, total = search_jobs_in_db(db, payload)
    return SearchResponse(
        query=payload.query,
        mode=payload.mode,
        total=total,
        limit=payload.limit,
        offset=payload.offset,
        results=results,
    )


@router.post("/agent/chat", response_model=AgentChatResponse, tags=["Agent"])
def agent_chat(
    payload: AgentChatRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AgentChatResponse:
    resp = run_gemini_agent(db, current_user, payload)
    history_entry = SearchHistory(
        user_id=current_user.id,
        query_text=payload.message,
        filters_json={"source": "agent_chat", "tools": resp.tool_calls_made},
        results_count=len(resp.recommended_jobs),
    )
    db.add(history_entry)
    db.commit()
    return resp


@router.post("/preferences", response_model=UserPreferenceOut, tags=["Preferences"])
def upsert_preferences(
    payload: UserPreferenceIn,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> UserPreferenceOut:
    pref = db.execute(
        select(UserPreference).where(UserPreference.user_id == current_user.id)
    ).scalar_one_or_none()
    if pref is None:
        pref = UserPreference(user_id=current_user.id, **payload.model_dump())
        db.add(pref)
    else:
        for k, v in payload.model_dump().items():
            setattr(pref, k, v)
    db.commit()
    db.refresh(pref)
    return UserPreferenceOut.model_validate(pref)


@router.get("/preferences/{user_id}", response_model=UserPreferenceOut, tags=["Preferences"])
def get_preferences(
    user_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> UserPreferenceOut:
    _ensure_owner(user_id, current_user)
    pref = db.execute(
        select(UserPreference).where(UserPreference.user_id == user_id)
    ).scalar_one_or_none()
    if not pref:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Preferences not found")
    return UserPreferenceOut.model_validate(pref)


@router.post("/saved-jobs", response_model=SavedJobOut, status_code=status.HTTP_201_CREATED, tags=["Saved Jobs"])
def save_job(
    payload: SavedJobIn,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> SavedJobOut:
    job = db.execute(select(Job).where(Job.job_id == payload.job_id)).scalar_one_or_none()
    if not job:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job not found")
    existing = db.execute(
        select(SavedJob).where(SavedJob.user_id == current_user.id, SavedJob.job_id == payload.job_id)
    ).scalar_one_or_none()
    if existing:
        existing.notes = payload.notes
        db.commit()
        db.refresh(existing)
        return SavedJobOut.model_validate(existing)
    saved = SavedJob(user_id=current_user.id, job_id=payload.job_id, notes=payload.notes)
    db.add(saved)
    db.commit()
    db.refresh(saved)
    return SavedJobOut(
        id=saved.id,
        user_id=saved.user_id,
        job_id=saved.job_id,
        notes=saved.notes,
        created_at=saved.created_at,
        job=None,
    )


@router.get("/saved-jobs/{user_id}", response_model=list[SavedJobOut], tags=["Saved Jobs"])
def list_saved_jobs(
    user_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[SavedJobOut]:
    _ensure_owner(user_id, current_user)
    rows = (
        db.execute(
            select(SavedJob)
            .options(
                joinedload(SavedJob.job).joinedload(Job.company),
                joinedload(SavedJob.job).joinedload(Job.skill_links).joinedload(JobSkill.skill),
            )
            .where(SavedJob.user_id == user_id)
            .order_by(SavedJob.created_at.desc())
        )
        .unique()
        .scalars()
        .all()
    )
    out = []
    for row in rows:
        out.append(
            SavedJobOut(
                id=row.id,
                user_id=row.user_id,
                job_id=row.job_id,
                notes=row.notes,
                created_at=row.created_at,
                job=_job_to_summary(row.job) if row.job else None,
            )
        )
    return out


@router.delete("/saved-jobs/{user_id}/{job_id}", status_code=status.HTTP_204_NO_CONTENT, tags=["Saved Jobs"])
def delete_saved_job(
    user_id: int,
    job_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> None:
    _ensure_owner(user_id, current_user)
    saved = db.execute(
        select(SavedJob).where(SavedJob.user_id == user_id, SavedJob.job_id == job_id)
    ).scalar_one_or_none()
    if not saved:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Saved job not found")
    db.delete(saved)
    db.commit()


@router.get("/search-history/{user_id}", response_model=list[SearchHistoryOut], tags=["Search History"])
def get_search_history(
    user_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[SearchHistoryOut]:
    _ensure_owner(user_id, current_user)
    rows = (
        db.execute(
            select(SearchHistory)
            .where(SearchHistory.user_id == user_id)
            .order_by(SearchHistory.created_at.desc())
            .limit(50)
        )
        .scalars()
        .all()
    )
    return [SearchHistoryOut.model_validate(r) for r in rows]
