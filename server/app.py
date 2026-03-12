"""FastAPI application for SSE transcript streaming server."""
import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict
from fastapi import FastAPI, Request, HTTPException, WebSocket
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, FileResponse
from fastapi.staticfiles import StaticFiles

from server.sse_manager import SSEManager
from server.ws_handler import handle_audio_stream


# Channel to participant role mapping
CHANNEL_TO_ROLE = {
    "from_customer": "CUSTOMER",
    "to_customer": "AGENT",
}


def transform_aws_transcribe_to_kinesis(data: dict[str, Any]) -> dict[str, Any]:
    """
    Transform AWS Transcribe format to Kinesis segment format.
    
    Supports both TRANSCRIPT_RAW_RESULT and TRANSCRIPT_RESULT event types.
    """
    event_type = data.get("event", "")
    channel = data.get("channel", "")
    contact_id = data.get("contact_id", "")
    timestamp_ms = data.get("timestamp_ms", 0)
    
    # Map channel to participant role
    participant_role = CHANNEL_TO_ROLE.get(channel, channel.upper())
    
    # Convert timestamp_ms to ISO format
    if timestamp_ms:
        absolute_time = datetime.fromtimestamp(
            timestamp_ms / 1000, tz=timezone.utc
        ).isoformat().replace("+00:00", "Z")
    else:
        absolute_time = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
    
    # Extract transcript text and metadata based on event type
    if event_type == "TRANSCRIPT_RAW_RESULT":
        result = data.get("result", {})
        is_partial = result.get("is_partial", data.get("is_partial", True))
        result_id = result.get("result_id", "")
        alternatives = result.get("alternatives", [])
        transcript_text = alternatives[0].get("transcript", "") if alternatives else ""
    elif event_type == "TRANSCRIPT_RESULT":
        is_partial = data.get("is_partial", False)
        result_id = data.get("result_id", "")
        transcript_text = data.get("transcript", "")
    else:
        # Unknown event type, try to extract what we can
        is_partial = data.get("is_partial", True)
        result_id = data.get("result_id", "")
        transcript_text = data.get("transcript", "")
    
    # Build Kinesis-compatible segment
    if is_partial:
        segment = {
            "Utterance": {
                "ParticipantId": participant_role,
                "ParticipantRole": participant_role,
                "Id": result_id,
                "TranscriptId": result_id,
                "PartialContent": transcript_text,
                "Time": {"AbsoluteTime": absolute_time},
            }
        }
    else:
        segment = {
            "Transcript": {
                "ParticipantId": participant_role,
                "ParticipantRole": participant_role,
                "Id": result_id,
                "Content": transcript_text,
                "Time": {"AbsoluteTime": absolute_time},
            }
        }
    
    return {
        "Segments": [segment],
        "ContactId": contact_id,
    }

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="SSE Transcript Server")

# CORS middleware for client access
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify allowed origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize SSE manager
sse_manager = SSEManager()

# Serve client HTML page
CLIENT_DIR = Path(__file__).parent.parent / "client"


@app.get("/")
async def root():
    """Serve the client HTML page."""
    return FileResponse(CLIENT_DIR / "index.html")


@app.get("/transcript-stream")
async def transcript_stream(request: Request):
    """SSE endpoint for clients to receive real-time transcript updates."""
    return await sse_manager.create_client_stream(request)


@app.post("/push")
async def push_data(data: Dict[str, Any]) -> JSONResponse:
    """Endpoint for Lambda to push transcript data to connected clients."""
    try:
        client_count = await sse_manager.broadcast(data)
        return JSONResponse(
            status_code=200,
            content={
                "status": "success",
                "clients": client_count,
                "message": f"Data broadcasted to {client_count} client(s)"
            }
        )
    except Exception as e:
        logger.error(f"Error broadcasting data: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to broadcast data: {str(e)}")


@app.get("/health")
async def health_check() -> Dict[str, Any]:
    """Health check endpoint."""
    return {
        "status": "healthy",
        "clients": sse_manager.get_client_count()
    }


@app.websocket("/push-audio-stream")
async def push_audio_stream(websocket: WebSocket):
    """WebSocket endpoint for Lambda to push audio streams for real-time transcription."""
    await handle_audio_stream(websocket, sse_manager)


@app.post("/push-aws-transcribe")
async def push_aws_transcribe(data: Dict[str, Any]) -> JSONResponse:
    """
    Endpoint for Lambda to push AWS Transcribe format transcript data.
    
    Accepts TRANSCRIPT_RAW_RESULT and TRANSCRIPT_RESULT event types,
    transforms them to Kinesis segment format, and broadcasts to clients.
    """
    try:
        # Transform AWS Transcribe format to Kinesis segment format
        kinesis_data = transform_aws_transcribe_to_kinesis(data)
        
        client_count = await sse_manager.broadcast(kinesis_data)
        return JSONResponse(
            status_code=200,
            content={
                "status": "success",
                "clients": client_count,
                "message": f"AWS Transcribe data broadcasted to {client_count} client(s)"
            }
        )
    except Exception as e:
        logger.error(f"Error broadcasting AWS Transcribe data: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to broadcast AWS Transcribe data: {str(e)}"
        )
