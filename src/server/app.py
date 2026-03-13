"""FastAPI application for SSE transcript streaming server."""
import logging
import os
from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from src.server.core import SSEManager, transform_aws_transcribe, CHANNEL_TO_ROLE
from src.server.routes import web_router, ai_router, lambda_router
from src.kvs_consumer.job_manager import job_manager
from src.transcript_storage import get_storage

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

IS_LOCAL = os.getenv("ENVIRONMENT", "local").lower() in ("local", "development", "dev")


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

app.include_router(web_router)
app.include_router(ai_router)
app.include_router(lambda_router)

sse_manager = SSEManager()
transcript_storage = get_storage()


@app.post("/push")
async def push_data(data: dict[str, Any], background_tasks: BackgroundTasks) -> JSONResponse:
    """Endpoint for Lambda to push AWS Transcribe format transcript data."""
    try:
        segment_data = transform_aws_transcribe(data)
        agent_username = data.get("agent_username")
        client_count = await sse_manager.broadcast(segment_data, agent_username)
        
        # Store final segments (non-blocking background task)
        if not data.get("is_partial", False):
            contact_id = data.get("contact_id", "")
            if contact_id:
                channel = data.get("channel", "")
                segment = {
                    "id": data.get("result_id", ""),
                    "contact_id": contact_id,
                    "agent_username": agent_username,
                    "channel": channel,
                    "participant_role": CHANNEL_TO_ROLE.get(channel, channel.upper()),
                    "content": data.get("transcript", ""),
                    "start_ms": data.get("start_ms", 0),
                    "end_ms": data.get("end_ms", 0),
                    "is_partial": False,
                    "timestamp": data.get("timestamp_ms", 0),
                }
                background_tasks.add_task(transcript_storage.append_segment, contact_id, segment)
        
        return JSONResponse(status_code=200, content={"status": "success", "clients": client_count})
    except Exception as e:
        logger.error(f"Error broadcasting data: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/health")
async def health_check() -> dict[str, Any]:
    """Health check endpoint."""
    return {
        "status": "healthy",
        "clients": sse_manager.get_client_count(),
        "active_jobs": job_manager.get_active_jobs(),
    }
