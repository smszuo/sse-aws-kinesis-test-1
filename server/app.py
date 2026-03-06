"""FastAPI application for SSE transcript streaming server."""
import logging
from pathlib import Path
from typing import Any, Dict
from fastapi import FastAPI, Request, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, FileResponse
from fastapi.staticfiles import StaticFiles

from server.sse_manager import SSEManager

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
