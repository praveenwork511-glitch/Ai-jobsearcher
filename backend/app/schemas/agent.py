"""Pydantic schemas for the Gemini AI Agent chat endpoint."""

from pydantic import BaseModel, Field
from app.schemas.job import JobSummaryOut


class ChatMessage(BaseModel):
    role: str = Field(..., pattern="^(user|assistant)$")
    content: str = Field(..., min_length=1, max_length=4000)


class AgentChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=2000)
    history: list[ChatMessage] = Field(default_factory=list, max_length=20)


class AgentChatResponse(BaseModel):
    reply: str
    tool_calls_made: list[str] = Field(default_factory=list)
    recommended_jobs: list[JobSummaryOut] = Field(default_factory=list)
    clarifying_questions: list[str] = Field(default_factory=list)
