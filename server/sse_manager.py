"""SSE client manager for handling connected clients and broadcasting messages."""
import asyncio
import json
import logging
from fastapi import Request
from sse_starlette.sse import EventSourceResponse

logger = logging.getLogger(__name__)


class SSEManager:
    """Manages SSE client connections and message broadcasting."""
    
    def __init__(self):
        self._clients: set[asyncio.Queue[str]] = set()
        self._lock: asyncio.Lock = asyncio.Lock()
    
    async def add_client(self, queue: asyncio.Queue[str]) -> None:
        """Add a new client to the manager."""
        async with self._lock:
            self._clients.add(queue)
            logger.info(f"Client connected. Total clients: {len(self._clients)}")
    
    async def remove_client(self, queue: asyncio.Queue[str]) -> None:
        """Remove a client from the manager."""
        async with self._lock:
            self._clients.discard(queue)
            logger.info(f"Client disconnected. Total clients: {len(self._clients)}")
    
    async def broadcast(self, data: dict[str, object]) -> int:
        """Broadcast data to all connected clients."""
        payload = f"data: {json.dumps(data)}\n\n"
        disconnected_clients: list[asyncio.Queue[str]] = []
        
        async with self._lock:
            clients_copy = self._clients.copy()
        
        for client_queue in clients_copy:
            try:
                await client_queue.put(payload)
            except Exception as e:
                logger.warning(f"Failed to send to client: {e}")
                disconnected_clients.append(client_queue)
        
        # Clean up disconnected clients
        if disconnected_clients:
            async with self._lock:
                for client_queue in disconnected_clients:
                    self._clients.discard(client_queue)
        
        active_clients = len(self._clients)
        logger.info(f"Broadcasted to {active_clients} clients")
        return active_clients
    
    def get_client_count(self) -> int:
        """Get the number of connected clients."""
        return len(self._clients)
    
    async def create_client_stream(self, request: Request) -> EventSourceResponse:
        """Create an SSE stream for a new client."""
        queue: asyncio.Queue[str] = asyncio.Queue()
        
        async def event_generator():
            await self.add_client(queue)
            try:
                while True:
                    if await request.is_disconnected():
                        break
                    
                    try:
                        message = await asyncio.wait_for(queue.get(), timeout=1.0)
                        yield message
                    except asyncio.TimeoutError:
                        # Send keepalive
                        yield ": keepalive\n\n"
            finally:
                await self.remove_client(queue)
        
        return EventSourceResponse(event_generator())
