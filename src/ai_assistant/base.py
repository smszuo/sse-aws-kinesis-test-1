"""Abstract base class for AI providers."""
from abc import ABC, abstractmethod
from typing import Any


class AIProvider(ABC):
    """Abstract interface for AI providers."""

    @abstractmethod
    def analyze(self, transcript: str) -> dict[str, Any]:
        """
        Analyze transcript and return structured insights.
        
        Args:
            transcript: The full transcript text to analyze
            
        Returns:
            Dictionary containing analysis results:
            - summary: Brief 2-3 sentence overview
            - sentiment: positive/neutral/negative
            - key_topics: List of main topics discussed
            - action_items: List of follow-up tasks
            - satisfaction_score: 1-10 rating
        """
        pass

    @abstractmethod
    def chat(
        self, 
        transcript: str, 
        message: str, 
        history: list[dict[str, str]] | None = None
    ) -> str:
        """
        Chat about the transcript, optionally with conversation history.
        
        Args:
            transcript: The full transcript text for context
            message: The user's question or message
            history: Optional list of previous messages in the conversation
                     Each dict has "role" (user/assistant) and "content"
                     
        Returns:
            The AI's response as a string
        """
        pass
