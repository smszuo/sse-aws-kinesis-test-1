"""SSE client manager for handling connected clients and broadcasting messages."""
import asyncio
import json
import logging
from dataclasses import dataclass

from fastapi import Request
from sse_starlette.sse import EventSourceResponse

logger = logging.getLogger(__name__)


@dataclass
class ClientConnection:
    """Represents a connected SSE client."""
    queue: asyncio.Queue[str]
    agent_username: str


class SSEManager:
    """Manages SSE client connections and message broadcasting."""
    
    def __init__(self):
        self._clients: dict[asyncio.Queue[str], ClientConnection] = {}
        self._lock: asyncio.Lock = asyncio.Lock()
    
    async def add_client(self, connection: ClientConnection) -> None:
        """Add a new client to the manager."""
        async with self._lock:
            self._clients[connection.queue] = connection
            logger.info(f"Client connected (agent: {connection.agent_username}). Total clients: {len(self._clients)}")
    
    async def remove_client(self, queue: asyncio.Queue[str]) -> None:
        """Remove a client from the manager."""
        async with self._lock:
            if queue in self._clients:
                agent = self._clients[queue].agent_username
                del self._clients[queue]
                logger.info(f"Client disconnected (agent: {agent}). Total clients: {len(self._clients)}")
    
    async def broadcast(self, data: dict[str, object], agent_username: str | None = None) -> int:
        """
        Broadcast data to connected clients.
        
        If agent_username is provided, only send to clients for that agent.
        """
        payload = f"data: {json.dumps(data)}\n\n"
        disconnected_queues: list[asyncio.Queue[str]] = []
        sent_count = 0
        
        async with self._lock:
            clients_copy = list(self._clients.values())
        
        for connection in clients_copy:
            # Filter by agent if specified
            if agent_username and connection.agent_username != agent_username:
                continue
            
            try:
                await connection.queue.put(payload)
                sent_count += 1
            except Exception as e:
                logger.warning(f"Failed to send to client: {e}")
                disconnected_queues.append(connection.queue)
        
        # Clean up disconnected clients
        if disconnected_queues:
            async with self._lock:
                for queue in disconnected_queues:
                    if queue in self._clients:
                        del self._clients[queue]
        
        logger.info(f"Broadcasted to {sent_count} client(s)" + (f" for agent {agent_username}" if agent_username else ""))
        return sent_count
    
    def get_client_count(self) -> int:
        """Get the number of connected clients."""
        return len(self._clients)
    
    async def create_client_stream(self, request: Request, agent_username: str) -> EventSourceResponse:
        """Create an SSE stream for a new client."""
        queue: asyncio.Queue[str] = asyncio.Queue()
        connection = ClientConnection(queue=queue, agent_username=agent_username)
        
        async def event_generator():
            await self.add_client(connection)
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
