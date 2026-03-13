"""Local file storage implementation for transcripts."""
import json
import logging
from pathlib import Path

from .base import TranscriptStorage

log = logging.getLogger(__name__)


class LocalFileStorage(TranscriptStorage):
    """Store transcripts in local files using JSONL format."""

    def __init__(self, base_dir: Path):
        """
        Initialize local file storage.
        
        Args:
            base_dir: Base directory for storing transcript files
        """
        self.base_dir = base_dir
        self.base_dir.mkdir(parents=True, exist_ok=True)
        log.info("LocalFileStorage initialized at: %s", self.base_dir)

    def _contact_dir(self, contact_id: str) -> Path:
        """Get or create directory for a specific contact."""
        # Sanitize contact_id for filesystem safety
        safe_id = contact_id.replace("/", "_").replace(":", "_")
        path = self.base_dir / safe_id
        path.mkdir(parents=True, exist_ok=True)
        return path

    def _segments_file(self, contact_id: str) -> Path:
        """Get the segments.jsonl file path for a contact."""
        return self._contact_dir(contact_id) / "segments.jsonl"

    def append_segment(self, contact_id: str, segment: dict) -> None:
        """Append a transcript segment to the JSONL file."""
        segments_file = self._segments_file(contact_id)
        try:
            with open(segments_file, "a", encoding="utf-8") as f:
                f.write(json.dumps(segment, ensure_ascii=False) + "\n")
            log.debug("Appended segment to %s", segments_file)
        except Exception as e:
            log.error("Failed to append segment for contact %s: %s", contact_id, e)
            raise

    def get_segments(self, contact_id: str) -> list[dict]:
        """Get all segments for a specific contact."""
        segments_file = self._segments_file(contact_id)
        if not segments_file.exists():
            return []
        
        segments = []
        try:
            with open(segments_file, "r", encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if line:
                        segments.append(json.loads(line))
        except Exception as e:
            log.error("Failed to read segments for contact %s: %s", contact_id, e)
            raise
        
        return segments

    def delete_segments(self, contact_id: str) -> bool:
        """Delete all segments for a specific contact."""
        contact_dir = self._contact_dir(contact_id)
        segments_file = self._segments_file(contact_id)
        
        if not segments_file.exists():
            return False
        
        try:
            segments_file.unlink()
            # Remove directory if empty
            if not any(contact_dir.iterdir()):
                contact_dir.rmdir()
            log.info("Deleted segments for contact %s", contact_id)
            return True
        except Exception as e:
            log.error("Failed to delete segments for contact %s: %s", contact_id, e)
            raise

    def list_contacts(self) -> list[str]:
        """List all contact IDs with stored transcripts."""
        if not self.base_dir.exists():
            return []
        
        contacts = []
        for item in self.base_dir.iterdir():
            if item.is_dir() and (item / "segments.jsonl").exists():
                contacts.append(item.name)
        
        return sorted(contacts)
