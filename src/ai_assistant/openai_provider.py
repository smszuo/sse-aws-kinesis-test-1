"""OpenAI implementation of AIProvider."""
import json
import logging
import os
from typing import Any

from openai import OpenAI

from .base import AIProvider
from .prompts import ANALYSIS_SYSTEM_PROMPT, ANALYSIS_USER_PROMPT, CHAT_SYSTEM_PROMPT

log = logging.getLogger(__name__)

# Base URL for work order system
WORK_ORDER_BASE_URL = os.getenv("WORK_ORDER_BASE_URL", "/work-orders")


class OpenAIProvider(AIProvider):
    """AI provider using OpenAI API."""

    def __init__(
        self,
        api_key: str,
        model: str = "gpt-4o",
        base_url: str | None = None,
    ):
        """
        Initialize OpenAI provider.
        
        Args:
            api_key: OpenAI API key
            model: Model name (default: gpt-4o)
            base_url: Optional custom base URL for API
        """
        self.model = model
        self.client = OpenAI(api_key=api_key, base_url=base_url)
        log.info("OpenAI provider initialized with model: %s", model)

    def analyze(self, transcript: str) -> dict[str, Any]:
        """Analyze transcript and return scenario with recommended action."""
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": ANALYSIS_SYSTEM_PROMPT},
                    {"role": "user", "content": ANALYSIS_USER_PROMPT.format(transcript=transcript)},
                ],
                temperature=0.3,  # Lower temperature for consistent analysis
                response_format={"type": "json_object"},
            )
            
            content = response.choices[0].message.content
            result = json.loads(content)
            
            # Validate required fields
            required_fields = ["scenario", "confidence", "summary"]
            for field in required_fields:
                if field not in result:
                    raise ValueError(f"Missing required field: {field}")
            
            # Normalize scenario
            valid_scenarios = ("work_order_request", "appointment_scheduling")
            if result["scenario"] not in valid_scenarios:
                result["scenario"] = "work_order_request"
            
            # Ensure confidence is within bounds
            result["confidence"] = max(0.0, min(1.0, float(result.get("confidence", 0.5))))
            
            # Ensure extracted_info exists
            if "extracted_info" not in result:
                result["extracted_info"] = {}
            
            return result
            
        except json.JSONDecodeError as e:
            log.error("Failed to parse OpenAI response as JSON: %s", e)
            raise ValueError("AI returned invalid JSON response") from e
        except Exception as e:
            log.error("OpenAI analysis failed: %s", e)
            raise

    def chat(
        self,
        transcript: str,
        message: str,
        history: list[dict[str, str]] | None = None,
    ) -> str:
        """Chat about the transcript with optional conversation history."""
        messages = [
            {"role": "system", "content": CHAT_SYSTEM_PROMPT.format(transcript=transcript)},
        ]
        
        # Add conversation history if provided
        if history:
            for msg in history:
                messages.append({
                    "role": msg.get("role", "user"),
                    "content": msg.get("content", ""),
                })
        
        # Add current message
        messages.append({"role": "user", "content": message})
        
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=0.7,  # Higher temperature for conversational responses
            )
            
            return response.choices[0].message.content
            
        except Exception as e:
            log.error("OpenAI chat failed: %s", e)
            raise
