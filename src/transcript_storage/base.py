"""Abstract base class for transcript storage."""
from abc import ABC, abstractmethod
from typing import Optional


class TranscriptStorage(ABC):
    """Abstract interface for transcript storage backends."""

    @abstractmethod
    def append_segment(self, contact_id: str, segment: dict) -> None:
        """
        Append a transcript segment to storage.
        
        Args:
            contact_id: Unique identifier for the contact/call
            segment: Transcript segment data to store
        """
        pass

    @abstractmethod
    def get_segments(self, contact_id: str) -> list[dict]:
        """
        Get all segments for a specific contact.
        
        Args:
            contact_id: Unique identifier for the contact/call
            
        Returns:
            List of transcript segments
        """
        pass

    @abstractmethod
    def delete_segments(self, contact_id: str) -> bool:
        """
        Delete all segments for a specific contact.
        
        Args:
            contact_id: Unique identifier for the contact/call
            
        Returns:
            True if deleted, False if not found
        """
        pass

    @abstractmethod
    def list_contacts(self) -> list[str]:
        """
        List all contact IDs with stored transcripts.
        
        Returns:
            List of contact IDs
        """
        pass
