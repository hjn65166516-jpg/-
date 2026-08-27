from __future__ import annotations

import inspect
from collections.abc import Sequence
from types import NoneType
from typing import get_type_hints

from backend.app.application.ports import (
    AgentStackAgentId,
    AgentStackPort,
    AgentStackProjectId,
    AgentStackSessionId,
    AgentStackTurnId,
    DeviceTransport,
    QuestProviderPort,
    VerifierPort,
    WorldRepositoryPort,
)
from backend.app.domain import (
    DerivedEvidence,
    DeviceAction,
    Quest,
    QuestEvent,
    VerifyResult,
)


PORTS = (
    DeviceTransport,
    AgentStackPort,
    QuestProviderPort,
    VerifierPort,
    WorldRepositoryPort,
)


def public_methods(port: type[object]) -> set[str]:
    return {
        name
        for name, member in port.__dict__.items()
        if not name.startswith("_") and inspect.isfunction(member)
    }


def test_all_five_application_ports_are_protocols() -> None:
    assert len(PORTS) == 5
    assert all(getattr(port, "_is_protocol", False) for port in PORTS)


def test_every_port_operation_is_async() -> None:
    for port in PORTS:
        for name in public_methods(port):
            assert inspect.iscoroutinefunction(getattr(port, name))


def test_device_transport_exposes_send_action_only() -> None:
    assert public_methods(DeviceTransport) == {"send_action"}
    signature = inspect.signature(DeviceTransport.send_action)
    hints = get_type_hints(DeviceTransport.send_action, include_extras=True)

    assert list(signature.parameters) == ["self", "action"]
    assert hints["action"] == DeviceAction
    assert hints["return"] is NoneType


def test_agent_stack_port_exposes_only_approved_operations() -> None:
    assert public_methods(AgentStackPort) == {
        "list_projects",
        "list_agents",
        "create_session",
        "start_turn",
    }


def test_list_agents_has_no_invented_project_context() -> None:
    assert list(inspect.signature(AgentStackPort.list_agents).parameters) == ["self"]
    assert get_type_hints(AgentStackPort.list_agents, include_extras=True)["return"] == Sequence[
        AgentStackAgentId
    ]


def test_agent_stack_operations_use_integration_id_types() -> None:
    project_hints = get_type_hints(
        AgentStackPort.list_projects, include_extras=True
    )
    session_hints = get_type_hints(
        AgentStackPort.create_session, include_extras=True
    )
    turn_hints = get_type_hints(AgentStackPort.start_turn, include_extras=True)

    assert project_hints["return"] == Sequence[AgentStackProjectId]
    assert session_hints == {
        "project_id": AgentStackProjectId,
        "agent_id": AgentStackAgentId | None,
        "return": AgentStackSessionId,
    }
    assert turn_hints == {
        "project_id": AgentStackProjectId,
        "session_id": AgentStackSessionId,
        "text": str,
        "return": AgentStackTurnId,
    }


def test_quest_provider_uses_domain_history_and_quest() -> None:
    assert public_methods(QuestProviderPort) == {"provide_quest"}
    hints = get_type_hints(QuestProviderPort.provide_quest, include_extras=True)

    assert hints == {
        "history": Sequence[QuestEvent],
        "return": Quest,
    }


def test_verifier_uses_domain_contracts_only() -> None:
    assert public_methods(VerifierPort) == {"verify"}
    hints = get_type_hints(VerifierPort.verify, include_extras=True)

    assert hints == {
        "quest": Quest,
        "evidence": DerivedEvidence,
        "return": VerifyResult,
    }


def test_world_repository_defines_event_append_only() -> None:
    assert public_methods(WorldRepositoryPort) == {"append_event"}
    hints = get_type_hints(WorldRepositoryPort.append_event, include_extras=True)

    assert hints == {"event": QuestEvent, "return": NoneType}
