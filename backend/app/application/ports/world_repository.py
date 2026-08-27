"""Persistent World event boundary."""

from __future__ import annotations

from typing import Protocol

from backend.app.domain import QuestEvent


class WorldRepositoryPort(Protocol):
    """Declare event persistence without defining storage models."""

    async def append_event(self, event: QuestEvent) -> None:
        """Persist a Domain event with implementation-level idempotency."""
        ...

