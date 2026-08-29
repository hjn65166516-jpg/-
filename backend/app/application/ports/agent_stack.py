"""Contract-derived Agent Stack application boundary."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Protocol


def _require_opaque_string(value: object, type_name: str) -> None:
    if type(value) is not str:
        raise TypeError(f"{type_name} value must be a string")
    if not value.strip():
        raise ValueError(f"{type_name} value must not be empty")


@dataclass(frozen=True, slots=True)
class AgentStackProjectId:
    """Opaque Agent Stack Project identifier; never a Domain UUID."""

    value: str

    def __post_init__(self) -> None:
        _require_opaque_string(self.value, type(self).__name__)


@dataclass(frozen=True, slots=True)
class AgentStackAgentId:
    """Opaque Agent Stack Agent identifier; never a Domain UUID."""

    value: str

    def __post_init__(self) -> None:
        _require_opaque_string(self.value, type(self).__name__)


@dataclass(frozen=True, slots=True)
class AgentStackSessionId:
    """Opaque Agent Stack Session identifier; never a Domain UUID."""

    value: str

    def __post_init__(self) -> None:
        _require_opaque_string(self.value, type(self).__name__)


@dataclass(frozen=True, slots=True)
class AgentStackTurnId:
    """Opaque Agent Stack Turn identifier; never a Domain UUID."""

    value: str

    def __post_init__(self) -> None:
        _require_opaque_string(self.value, type(self).__name__)


class AgentStackPort(Protocol):
    """Minimal Project, Agent, Session, and Turn boundary from OpenAPI."""

    async def list_projects(self) -> Sequence[AgentStackProjectId]:
        """Return Project identifiers visible to the acting identity."""
        ...

    async def list_agents(self) -> Sequence[AgentStackAgentId]:
        """Return active Agent identifiers without invented Project context."""
        ...

    async def create_session(
        self,
        project_id: AgentStackProjectId,
        agent_id: AgentStackAgentId | None = None,
    ) -> AgentStackSessionId:
        """Create a Session in Project context with an optional Agent."""
        ...

    async def start_turn(
        self,
        project_id: AgentStackProjectId,
        session_id: AgentStackSessionId,
        text: str,
    ) -> AgentStackTurnId:
        """Start a text Turn in the selected Project and Session context."""
        ...

