"""Routes for AWS Lambda integration."""
from fastapi import APIRouter, HTTPException

from src.server.core.agent_store import get_agent_status
from src.kvs_consumer.models import StreamStatusRequest
from src.kvs_consumer.job_manager import job_manager

router = APIRouter(tags=["Lambda"])


@router.get("/agents/{agent_username}/audio-processing")
async def get_agent_audio_processing(agent_username: str):
    """Get audio processing status for an agent."""
    status = get_agent_status(agent_username)
    if status is None:
        raise HTTPException(status_code=404, detail=f"Agent '{agent_username}' not found")
    return {"enabled": status}


@router.post("/contacts/streams/status")
async def contact_stream_status(request: StreamStatusRequest):
    """Handle stream start/stop signals from Lambda."""
    if request.StreamStatus == "Started":
        await job_manager.enqueue(request)
    else:
        await job_manager.cancel(request.ContactId)
    return {"status": "ok"}
