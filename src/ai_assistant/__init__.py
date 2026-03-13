"""AI Assistant module for transcript analysis and chat."""
from .base import AIProvider
from .openai_provider import OpenAIProvider
from .config import get_ai_provider
from .models import (
    AnalysisRequest,
    AnalysisResponse,
    ExtractedInfo,
    RecommendedAction,
    ChatRequest,
    ChatResponse,
)

__all__ = [
    "AIProvider",
    "OpenAIProvider",
    "get_ai_provider",
    "AnalysisRequest",
    "AnalysisResponse",
    "ExtractedInfo",
    "RecommendedAction",
    "ChatRequest",
    "ChatResponse",
]
