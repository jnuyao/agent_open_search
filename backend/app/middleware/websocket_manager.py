from fastapi import WebSocket
from typing import Dict, List
import logging

logger = logging.getLogger(__name__)

class ConnectionManager:
    """Manages active WebSocket connections."""
    def __init__(self):
        self.active_connections: Dict[str, WebSocket] = {}

    async def connect(self, websocket: WebSocket, client_id: str):
        """Accepts a new WebSocket connection."""
        await websocket.accept()
        self.active_connections[client_id] = websocket
        logger.info(f"Client connected: {client_id}. Total connections: {len(self.active_connections)}")

    def disconnect(self, client_id: str):
        """Closes and removes a WebSocket connection."""
        if client_id in self.active_connections:
            del self.active_connections[client_id]
            logger.info(f"Client disconnected: {client_id}. Total connections: {len(self.active_connections)}")
        else:
            logger.warning(f"Attempted to disconnect non-existent client: {client_id}")

    async def send_personal_message(self, message: str, client_id: str):
        """Sends a message to a specific client."""
        if client_id in self.active_connections:
            websocket = self.active_connections[client_id]
            await websocket.send_text(message)
            logger.info(f"Sent message to {client_id}.")
        else:
            logger.warning(f"Attempted to send message to non-existent client: {client_id}")

    async def broadcast(self, message: str):
        """Sends a message to all connected clients."""
        for connection in self.active_connections.values():
            await connection.send_text(message)