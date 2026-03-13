"""FastAPI application for SSE transcript streaming server."""
import logging
import os
import uuid
from contextlib import asynccontextmanager
from datetime import datetime, timezone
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
from src.ai_assistant import (
    get_ai_provider,
    AnalysisRequest,
    AnalysisResponse,
    ChatRequest,
    ChatResponse,
)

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

# In-memory conversation store for multi-turn chat
# Key: conversation_id, Value: list of {"role": str, "content": str}
_conversation_store: dict[str, list[dict[str, str]]] = {}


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


# ============================================================================
# AI Transcript Analysis & Chat Endpoints
# ============================================================================

def _get_transcript_text(contact_id: str) -> str:
    """Load transcript segments and format as readable text."""
    segments = transcript_storage.get_segments(contact_id)
    if not segments:
        raise HTTPException(
            status_code=404,
            detail=f"No transcript found for contact: {contact_id}"
        )
    
    # Format segments into readable transcript
    lines = []
    for seg in segments:
        role = seg.get("participant_role", "UNKNOWN")
        content = seg.get("content", "")
        if content:
            lines.append(f"{role}: {content}")
    
    return "\n".join(lines)


@app.post("/transcripts/{contact_id}/analyze", response_model=AnalysisResponse)
async def analyze_transcript(
    contact_id: str,
    request: AnalysisRequest | None = None,
):
    """
    Analyze a transcript and return structured insights.
    
    Returns summary, sentiment, key topics, action items, and satisfaction score.
    """
    provider_name = request.provider if request else "openai"
    
    try:
        transcript_text = _get_transcript_text(contact_id)
        ai_provider = get_ai_provider(provider_name)
        analysis = ai_provider.analyze(transcript_text)
        
        return AnalysisResponse(
            contact_id=contact_id,
            summary=analysis["summary"],
            sentiment=analysis["sentiment"],
            key_topics=analysis["key_topics"],
            action_items=analysis["action_items"],
            satisfaction_score=analysis["satisfaction_score"],
            analyzed_at=datetime.now(timezone.utc),
        )
    except HTTPException:
        raise
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Analysis failed for {contact_id}: {e}")
        raise HTTPException(status_code=500, detail=f"Analysis failed: {str(e)}")


@app.post("/transcripts/{contact_id}/chat", response_model=ChatResponse)
async def chat_transcript(contact_id: str, request: ChatRequest):
    """
    Chat with AI about the transcript.
    
    Supports multi-turn conversations using conversation_id.
    """
    try:
        transcript_text = _get_transcript_text(contact_id)
        ai_provider = get_ai_provider()
        
        # Get or create conversation history
        conversation_id = request.conversation_id or str(uuid.uuid4())
        history = _conversation_store.get(conversation_id, [])
        
        # Get AI response
        response_text = ai_provider.chat(
            transcript=transcript_text,
            message=request.message,
            history=history if history else None,
        )
        
        # Update conversation history
        history.append({"role": "user", "content": request.message})
        history.append({"role": "assistant", "content": response_text})
        _conversation_store[conversation_id] = history
        
        return ChatResponse(
            contact_id=contact_id,
            response=response_text,
            conversation_id=conversation_id,
        )
    except HTTPException:
        raise
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Chat failed for {contact_id}: {e}")
        raise HTTPException(status_code=500, detail=f"Chat failed: {str(e)}")
