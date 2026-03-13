"""Configuration and factory for AI providers."""
import os
import logging

from .base import AIProvider
from .openai_provider import OpenAIProvider

log = logging.getLogger(__name__)

# Configuration from environment variables
AI_PROVIDER = os.getenv("AI_PROVIDER", "openai").lower()
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o")
OPENAI_BASE_URL = os.getenv("OPENAI_BASE_URL")  # Optional custom endpoint


def get_ai_provider(provider: str | None = None) -> AIProvider:
    """
    Factory function to get the configured AI provider instance.
    
    Args:
        provider: Optional provider name override. If not provided,
                  uses AI_PROVIDER environment variable.
                  
    Returns:
        Configured AIProvider instance
        
    Raises:
        ValueError: If provider is not supported or required config is missing
    """
    provider_name = (provider or AI_PROVIDER).lower()
    
    if provider_name == "openai":
        if not OPENAI_API_KEY:
            raise ValueError(
                "OPENAI_API_KEY environment variable must be set for OpenAI provider."
            )
        return OpenAIProvider(
            api_key=OPENAI_API_KEY,
            model=OPENAI_MODEL,
            base_url=OPENAI_BASE_URL if OPENAI_BASE_URL else None,
        )
    
    raise ValueError(f"Unsupported AI provider: {provider_name}. Supported: openai")
