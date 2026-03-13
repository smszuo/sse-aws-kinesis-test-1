"""Core server components."""
from src.server.core.sse_manager import SSEManager
from src.server.core.transformer import transform_aws_transcribe, CHANNEL_TO_ROLE
from src.server.core.agent_store import agent_exists, get_agent_status

# Shared singleton instance
sse_manager = SSEManager()

__all__ = [
    "SSEManager",
    "sse_manager",
    "transform_aws_transcribe",
    "CHANNEL_TO_ROLE",
    "agent_exists",
    "get_agent_status",
]
