"""Configuration for KVS consumer jobs."""
import os
from pathlib import Path

from dotenv import load_dotenv

# Load .env file from project root
load_dotenv(Path(__file__).parent.parent.parent / ".env")

# Job timeout in seconds (default: 5 minutes)
JOB_TIMEOUT_SECONDS = int(os.getenv("KVS_JOB_TIMEOUT", "300"))

# HTTP endpoint to push transcript results
PUSH_HTTP_URL = os.getenv("PUSH_HTTP_URL", "http://localhost:8091/push")

# AWS region for KVS and Transcribe
AWS_REGION = os.getenv("AWS_REGION", "us-east-1")

# Transcribe language code
TRANSCRIBE_LANGUAGE_CODE = os.getenv("TRANSCRIBE_LANGUAGE_CODE", "en-US")

# Whether to emit partial (interim) results
ENABLE_PARTIAL_RESULTS = os.getenv("ENABLE_PARTIAL_RESULTS", "false").lower() == "true"

# Audio constants
SAMPLE_RATE = 8000   # Hz
CHANNELS = 1         # mono per track
SAMPLE_WIDTH = 2     # bytes (16-bit)
CHUNK_MS = 200       # milliseconds per chunk
CHUNK_BYTES = SAMPLE_RATE * SAMPLE_WIDTH * CHUNK_MS // 1000  # 3200 bytes
