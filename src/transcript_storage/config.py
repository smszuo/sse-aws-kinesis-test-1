"""Configuration and factory for transcript storage."""
import os
from pathlib import Path

from .base import TranscriptStorage
from .local_storage import LocalFileStorage
from .s3_storage import S3Storage

# Environment variable names
ENV_STORAGE_TYPE = "TRANSCRIPT_STORAGE"
ENV_S3_BUCKET = "TRANSCRIPT_S3_BUCKET"
ENV_S3_PREFIX = "TRANSCRIPT_S3_PREFIX"
ENV_AWS_REGION = "AWS_REGION"

# Defaults
DEFAULT_STORAGE_TYPE = "local"
DEFAULT_S3_PREFIX = "transcripts"
DEFAULT_LOCAL_PATH = Path(__file__).parent.parent.parent / "data" / "transcripts"

# Singleton storage instance
_storage_instance: TranscriptStorage | None = None


def get_storage() -> TranscriptStorage:
    """
    Get the configured transcript storage instance.
    
    Uses environment variables for configuration:
    - TRANSCRIPT_STORAGE: "local" (default) or "s3"
    - TRANSCRIPT_S3_BUCKET: S3 bucket name (required if storage=s3)
    - TRANSCRIPT_S3_PREFIX: S3 key prefix (default: "transcripts")
    - AWS_REGION: AWS region for S3 (optional)
    
    Returns:
        TranscriptStorage instance (singleton)
    
    Raises:
        ValueError: If S3 storage is configured but bucket is not set
    """
    global _storage_instance
    
    if _storage_instance is not None:
        return _storage_instance
    
    storage_type = os.getenv(ENV_STORAGE_TYPE, DEFAULT_STORAGE_TYPE).lower()
    
    if storage_type == "s3":
        bucket = os.getenv(ENV_S3_BUCKET)
        if not bucket:
            raise ValueError(
                f"S3 storage requires {ENV_S3_BUCKET} environment variable to be set"
            )
        prefix = os.getenv(ENV_S3_PREFIX, DEFAULT_S3_PREFIX)
        region = os.getenv(ENV_AWS_REGION)
        _storage_instance = S3Storage(bucket=bucket, prefix=prefix, region=region)
    else:
        # Default to local storage
        _storage_instance = LocalFileStorage(base_dir=DEFAULT_LOCAL_PATH)
    
    return _storage_instance


def reset_storage() -> None:
    """Reset the storage singleton (useful for testing)."""
    global _storage_instance
    _storage_instance = None
