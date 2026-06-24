import json
import asyncio
from typing import Dict, Set, Optional, Any
from fastapi import WebSocket
from datetime import datetime


class ConnectionManager:
    """Manages WebSocket connections per auction room."""

    def __init__(self):
        # auction_id -> set of websocket connections
        self.rooms: Dict[str, Set[WebSocket]] = {}
        # user_id -> websocket (for personal notifications)
        self.user_connections: Dict[str, WebSocket] = {}

    async def connect(self, websocket: WebSocket, auction_id: str, user_id: Optional[str] = None):
        await websocket.accept()
        if auction_id not in self.rooms:
            self.rooms[auction_id] = set()
        self.rooms[auction_id].add(websocket)
        if user_id:
            self.user_connections[user_id] = websocket

    async def disconnect(self, websocket: WebSocket, auction_id: str, user_id: Optional[str] = None):
        if auction_id in self.rooms:
            self.rooms[auction_id].discard(websocket)
            if not self.rooms[auction_id]:
                del self.rooms[auction_id]
        if user_id and user_id in self.user_connections:
            del self.user_connections[user_id]

    async def broadcast_to_auction(self, auction_id: str, message: dict):
        """Broadcast message to all connections in an auction room."""
        if auction_id not in self.rooms:
            return
        dead = set()
        data = json.dumps(message, default=str)
        for connection in self.rooms[auction_id]:
            try:
                await connection.send_text(data)
            except Exception:
                dead.add(connection)
        # Clean up dead connections
        for conn in dead:
            self.rooms[auction_id].discard(conn)

    async def send_to_user(self, user_id: str, message: dict):
        """Send a personal notification to a specific user."""
        if user_id in self.user_connections:
            try:
                await self.user_connections[user_id].send_text(json.dumps(message, default=str))
            except Exception:
                del self.user_connections[user_id]

    def get_room_size(self, auction_id: str) -> int:
        return len(self.rooms.get(auction_id, set()))


# Global singleton
manager = ConnectionManager()
