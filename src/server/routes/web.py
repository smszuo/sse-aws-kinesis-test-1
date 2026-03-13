"""Routes for web client."""
from pathlib import Path

from fastapi import APIRouter, Request, HTTPException
from fastapi.responses import FileResponse

from src.server.core.sse_manager import SSEManager
from src.server.core.agent_store import agent_exists

router = APIRouter(tags=["Web"])

sse_manager = SSEManager()
CLIENT_DIR = Path(__file__).parent.parent.parent.parent / "client"


@router.get("/")
async def root():
    """Serve the client HTML page."""
    return FileResponse(CLIENT_DIR / "index.html")


@router.post("/login")
async def login(username: str):
    """Validate agent username and return session info."""
    if not agent_exists(username):
        raise HTTPException(status_code=404, detail="Invalid agent username")
    return {"agent_username": username}


@router.get("/transcript-stream")
async def transcript_stream(request: Request, agent_username: str):
    """SSE endpoint for clients to receive real-time transcript updates."""
    if not agent_exists(agent_username):
        raise HTTPException(status_code=404, detail="Invalid agent username")
    return await sse_manager.create_client_stream(request, agent_username)
