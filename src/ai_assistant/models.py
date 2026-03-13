"""Pydantic models for AI assistant requests and responses."""
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class AnalysisRequest(BaseModel):
    """Request body for transcript analysis."""
    provider: str = Field(default="openai", description="AI provider to use")


class AnalysisResponse(BaseModel):
    """Response from transcript analysis."""
    contact_id: str
    summary: str
    sentiment: Literal["positive", "neutral", "negative"]
    key_topics: list[str]
    action_items: list[str]
    satisfaction_score: float = Field(ge=1.0, le=10.0)
    analyzed_at: datetime = Field(default_factory=datetime.utcnow)


class ChatRequest(BaseModel):
    """Request body for transcript chat."""
    message: str = Field(min_length=1, description="User's question or message")
    conversation_id: str | None = Field(
        default=None, 
        description="Optional session ID for multi-turn conversations"
    )


class ChatResponse(BaseModel):
    """Response from transcript chat."""
    contact_id: str
    response: str
    conversation_id: str
