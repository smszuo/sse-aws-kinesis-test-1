"""S3 storage implementation for transcripts."""
import json
import logging

import boto3
from botocore.exceptions import ClientError

from .base import TranscriptStorage

log = logging.getLogger(__name__)


class S3Storage(TranscriptStorage):
    """Store transcripts in S3 using JSONL format."""

    def __init__(self, bucket: str, prefix: str = "transcripts", region: str | None = None):
        """
        Initialize S3 storage.
        
        Args:
            bucket: S3 bucket name
            prefix: Key prefix for transcript files
            region: AWS region (optional, uses default if not specified)
        """
        self.bucket = bucket
        self.prefix = prefix.rstrip("/")
        self.s3 = boto3.client("s3", region_name=region) if region else boto3.client("s3")
        log.info("S3Storage initialized: s3://%s/%s/", self.bucket, self.prefix)

    def _key(self, contact_id: str) -> str:
        """Get the S3 key for a contact's segments file."""
        # Sanitize contact_id for S3 key safety
        safe_id = contact_id.replace(":", "_")
        return f"{self.prefix}/{safe_id}/segments.jsonl"

    def append_segment(self, contact_id: str, segment: dict) -> None:
        """Append a transcript segment to the JSONL file in S3."""
        key = self._key(contact_id)
        
        # Get existing content
        existing = ""
        try:
            response = self.s3.get_object(Bucket=self.bucket, Key=key)
            existing = response["Body"].read().decode("utf-8")
        except ClientError as e:
            if e.response["Error"]["Code"] != "NoSuchKey":
                log.error("Failed to get existing segments for contact %s: %s", contact_id, e)
                raise
            # File doesn't exist yet, start fresh
        
        # Append new segment
        new_line = json.dumps(segment, ensure_ascii=False) + "\n"
        new_content = existing + new_line
        
        try:
            self.s3.put_object(
                Bucket=self.bucket,
                Key=key,
                Body=new_content.encode("utf-8"),
                ContentType="application/x-ndjson",
            )
            log.debug("Appended segment to s3://%s/%s", self.bucket, key)
        except ClientError as e:
            log.error("Failed to append segment for contact %s: %s", contact_id, e)
            raise

    def get_segments(self, contact_id: str) -> list[dict]:
        """Get all segments for a specific contact."""
        key = self._key(contact_id)
        
        try:
            response = self.s3.get_object(Bucket=self.bucket, Key=key)
            content = response["Body"].read().decode("utf-8")
            segments = []
            for line in content.strip().split("\n"):
                if line:
                    segments.append(json.loads(line))
            return segments
        except ClientError as e:
            if e.response["Error"]["Code"] == "NoSuchKey":
                return []
            log.error("Failed to get segments for contact %s: %s", contact_id, e)
            raise

    def delete_segments(self, contact_id: str) -> bool:
        """Delete all segments for a specific contact."""
        key = self._key(contact_id)
        
        try:
            # Check if exists first
            self.s3.head_object(Bucket=self.bucket, Key=key)
        except ClientError as e:
            if e.response["Error"]["Code"] == "404":
                return False
            raise
        
        try:
            self.s3.delete_object(Bucket=self.bucket, Key=key)
            log.info("Deleted segments for contact %s from S3", contact_id)
            return True
        except ClientError as e:
            log.error("Failed to delete segments for contact %s: %s", contact_id, e)
            raise

    def list_contacts(self) -> list[str]:
        """List all contact IDs with stored transcripts."""
        contacts = set()
        
        try:
            paginator = self.s3.get_paginator("list_objects_v2")
            for page in paginator.paginate(Bucket=self.bucket, Prefix=f"{self.prefix}/"):
                for obj in page.get("Contents", []):
                    key = obj["Key"]
                    # Extract contact_id from key: prefix/contact_id/segments.jsonl
                    parts = key.split("/")
                    if len(parts) >= 2 and parts[-1] == "segments.jsonl":
                        contacts.add(parts[-2])
        except ClientError as e:
            log.error("Failed to list contacts from S3: %s", e)
            raise
        
        return sorted(contacts)
