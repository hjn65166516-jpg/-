from __future__ import annotations

from dataclasses import FrozenInstanceError, fields
from uuid import UUID, uuid4

import pytest

from backend.app.application.ports import (
    AgentStackAgentId,
    AgentStackProjectId,
    AgentStackSessionId,
    AgentStackTurnId,
)


ID_TYPES = (
    AgentStackProjectId,
    AgentStackAgentId,
    AgentStackSessionId,
    AgentStackTurnId,
)


@pytest.mark.parametrize("id_type", ID_TYPES)
def test_agent_stack_ids_wrap_opaque_strings(id_type: type[object]) -> None:
    value = "integration_owned_id"
    identifier = id_type(value)  # type: ignore[call-arg]

    assert identifier.value == value  # type: ignore[attr-defined]
    assert [(field.name, field.type) for field in fields(identifier)] == [
        ("value", "str")
    ]
    assert not isinstance(identifier, UUID)


@pytest.mark.parametrize("id_type", ID_TYPES)
@pytest.mark.parametrize("invalid", [None, 1, b"id", "", "   "])
def test_agent_stack_ids_reject_non_string_or_blank_values(
    id_type: type[object], invalid: object
) -> None:
    with pytest.raises((TypeError, ValueError)):
        id_type(invalid)  # type: ignore[call-arg]


@pytest.mark.parametrize("id_type", ID_TYPES)
def test_agent_stack_ids_reject_domain_uuid_objects(id_type: type[object]) -> None:
    with pytest.raises(TypeError):
        id_type(uuid4())  # type: ignore[call-arg]


def test_uuid_shaped_string_remains_an_opaque_integration_string() -> None:
    value = str(uuid4())
    identifier = AgentStackSessionId(value)

    assert identifier.value == value
    assert type(identifier.value) is str
    assert not isinstance(identifier, UUID)


def test_agent_stack_id_types_are_not_interchangeable() -> None:
    value = "same_wire_value"
    identifiers = [id_type(value) for id_type in ID_TYPES]

    assert len(set(identifiers)) == len(ID_TYPES)
    assert all(type(left) is not type(right) for left, right in zip(identifiers, identifiers[1:]))


@pytest.mark.parametrize("id_type", ID_TYPES)
def test_agent_stack_ids_are_immutable(id_type: type[object]) -> None:
    identifier = id_type("immutable")  # type: ignore[call-arg]

    with pytest.raises(FrozenInstanceError):
        identifier.value = "changed"  # type: ignore[attr-defined,misc]

