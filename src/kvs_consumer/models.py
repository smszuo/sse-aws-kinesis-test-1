"""Pydantic models for KVS consumer API."""
from typing import Literal

from pydantic import BaseModel


class StreamStatusRequest(BaseModel):
    """Request model for stream status endpoint."""
    ContactId: str
    AgentUsername: str
    StreamArn: str
    StreamStatus: Literal["Started", "Stopped"]
