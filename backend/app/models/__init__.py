"""Export all SQLAlchemy models for Alembic autogenerate and application use."""

from app.database.session import Base
from app.models.job import Company, Job, JobSkill, SavedJob, SearchHistory, Skill
from app.models.user import User, UserPreference, UserProfile

__all__ = [
    "Base",
    "User",
    "UserProfile",
    "UserPreference",
    "Company",
    "Skill",
    "Job",
    "JobSkill",
    "SavedJob",
    "SearchHistory",
]
