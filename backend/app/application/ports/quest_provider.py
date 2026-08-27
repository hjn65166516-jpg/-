"""Quest candidate provider boundary."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Protocol

from backend.app.domain import Quest, QuestEvent


class QuestProviderPort(Protocol):
    """Provide a schema-valid but still untrusted Quest candidate."""

    async def provide_quest(self, history: Sequence[QuestEvent]) -> Quest:
        """Return a Domain Quest candidate from Domain event history."""
        ...

