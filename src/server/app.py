"""FastAPI application for SSE transcript streaming server."""
import logging
import os
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

from fastapi import FastAPI, Request, HTTPException, BackgroundTasks

# Detect if running in local/development environment
IS_LOCAL = os.getenv("ENVIRONMENT", "local").lower() in ("local", "development", "dev")
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, FileResponse

from src.server.sse_manager import SSEManager
from src.server.transformer import transform_aws_transcribe
from src.server.agent_store import agent_exists, get_agent_status
from src.kvs_consumer.models import StreamStatusRequest
from src.kvs_consumer.job_manager import job_manager
from src.transcript_storage import get_storage

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Manage application lifespan - startup and shutdown."""
    await job_manager.start()
    yield
    await job_manager.stop()


app = FastAPI(
    title="SSE Transcript Server",
    lifespan=lifespan,
    docs_url="/docs" if IS_LOCAL else None,
    redoc_url="/redoc" if IS_LOCAL else None,
    openapi_url="/openapi.json" if IS_LOCAL else None,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

sse_manager = SSEManager()
transcript_storage = get_storage()
CLIENT_DIR = Path(__file__).parent.parent.parent / "client"


@app.get("/")
async def root():
    """Serve the client HTML page."""
    return FileResponse(CLIENT_DIR / "index.html")


@app.post("/login")
async def login(username: str):
    """Validate agent username and return session info."""
    if not agent_exists(username):
        raise HTTPException(status_code=404, detail="Invalid agent username")
    return {"agent_username": username}


@app.get("/transcript-stream")
async def transcript_stream(request: Request, agent_username: str):
    """SSE endpoint for clients to receive real-time transcript updates."""
    if not agent_exists(agent_username):
        raise HTTPException(status_code=404, detail="Invalid agent username")
    return await sse_manager.create_client_stream(request, agent_username)


@app.post("/push")
async def push_data(data: dict[str, Any], background_tasks: BackgroundTasks) -> JSONResponse:
    """Endpoint for Lambda to push AWS Transcribe format transcript data."""
    try:
        segment_data = transform_aws_transcribe(data)
        # Extract agent_username for filtering (if present)
        agent_username = data.get("agent_username")
        client_count = await sse_manager.broadcast(segment_data, agent_username)
        
        # Store final segments (non-blocking background task)
        if not data.get("is_partial", False):
            contact_id = data.get("contact_id", "")
            if contact_id:
                segment = {
                    "id": data.get("result_id", ""),
                    "contact_id": contact_id,
                    "agent_username": agent_username,
                    "channel": data.get("channel", ""),
                    "participant_role": "CUSTOMER" if data.get("channel") == "from_customer" else "AGENT",
                    "content": data.get("transcript", ""),
                    "start_ms": data.get("start_ms", 0),
                    "end_ms": data.get("end_ms", 0),
                    "is_partial": False,
                    "timestamp": data.get("timestamp_ms", 0),
                }
                background_tasks.add_task(transcript_storage.append_segment, contact_id, segment)
        
        return JSONResponse(
            status_code=200,
            content={"status": "success", "clients": client_count}
        )
    except Exception as e:
        logger.error(f"Error broadcasting data: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/agents/{agent_username}/audio-processing")
async def get_agent_audio_processing(agent_username: str):
    """Get audio processing status for an agent."""
    status = get_agent_status(agent_username)
    if status is None:
        raise HTTPException(status_code=404, detail=f"Agent '{agent_username}' not found")
    return {"enabled": status}


@app.post("/contacts/streams/status")
async def contact_stream_status(request: StreamStatusRequest):
    """Handle stream start/stop signals from Lambda."""
    if request.StreamStatus == "Started":
        await job_manager.enqueue(request)
    else:
        await job_manager.cancel(request.ContactId)
    return {"status": "ok"}


@app.get("/health")
async def health_check() -> dict[str, Any]:
    """Health check endpoint."""
    return {
        "status": "healthy",
        "clients": sse_manager.get_client_count(),
        "active_jobs": job_manager.get_active_jobs(),
    }
