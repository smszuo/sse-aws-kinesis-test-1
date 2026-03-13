"""Pydantic models for AI assistant requests and responses."""
from datetime import datetime, timezone
from typing import Literal

from pydantic import BaseModel, Field


class AnalysisRequest(BaseModel):
    """Request body for transcript analysis."""
    provider: str = Field(default="openai", description="AI provider to use")


class ExtractedInfo(BaseModel):
    """Information extracted from transcript."""
    asset_type: str | None = Field(default=None, description="Type of equipment/asset")
    issue_description: str | None = Field(default=None, description="Description of the problem")
    customer_address: str | None = Field(default=None, description="Customer's address")
    priority: Literal["urgent", "normal", "low"] = Field(default="normal")
    work_order_number: str | None = Field(default=None, description="Work order number if mentioned")


class RecommendedAction(BaseModel):
    """Recommended action for the agent."""
    type: str = Field(description="Action type (e.g., create_work_order)")
    label: str = Field(description="Display label for the action button")
    url: str = Field(description="URL to navigate to")
    prefill: dict | None = Field(default=None, description="Data to prefill in the form")


class AnalysisResponse(BaseModel):
    """Response from transcript analysis."""
    contact_id: str
    scenario: Literal["work_order_request", "appointment_scheduling"]
    confidence: float = Field(ge=0.0, le=1.0)
    summary: str
    extracted_info: ExtractedInfo | None = None
    recommended_action: RecommendedAction | None = None
    analyzed_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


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
