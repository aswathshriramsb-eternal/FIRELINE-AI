"""Isolated WebSocket channel managers for System A (Operations) and System B (Community)."""
from __future__ import annotations

import json
from typing import Any

from fastapi import WebSocket


class AlertWebSocketManager:
    def __init__(self, channel_name: str = "alerts") -> None:
        self.channel_name = channel_name
        self._connections: set[WebSocket] = set()

    @property
    def active_count(self) -> int:
        return len(self._connections)

    async def connect(self, ws: WebSocket) -> None:
        await ws.accept()
        self._connections.add(ws)

    def disconnect(self, ws: WebSocket) -> None:
        self._connections.discard(ws)

    async def broadcast_event(self, event_type: str, payload: dict[str, Any]) -> int:
        """Broadcast JSON event to all clients on this channel; returns successful sends."""
        if not self._connections:
            return 0
        message = json.dumps({"type": event_type, "channel": self.channel_name, "alert": payload})
        dead: list[WebSocket] = []
        sent = 0
        for ws in list(self._connections):
            try:
                await ws.send_text(message)
                sent += 1
            except Exception:
                dead.append(ws)
        for ws in dead:
            self.disconnect(ws)
        return sent


class DualWebSocketHub:
    """Keeps System A (operations + legacy /ws/alerts) strictly isolated from System B (community)."""

    def __init__(self) -> None:
        self.legacy = AlertWebSocketManager("legacy")
        self.operations = AlertWebSocketManager("operations")
        self.community = AlertWebSocketManager("community")

    def counts(self) -> dict[str, int]:
        return {
            "legacy": self.legacy.active_count,
            "operations": self.operations.active_count,
            "community": self.community.active_count,
            "total": self.legacy.active_count + self.operations.active_count + self.community.active_count,
        }
