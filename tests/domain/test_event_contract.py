from __future__ import annotations

import copy
import json

import pytest
from pydantic import ValidationError

from backend.app.domain.enums import EventType
from backend.app.domain.event import QUEST_EVENT_ADAPTER


IDS = {
    "event_id": "74e7607e-62ad-4385-a14a-490f0097f933",
    "quest_id": "3f6111d8-16b1-4c39-b7c3-e9219fe9a6b4",
    "session_id": "1de7755d-2391-44c6-9f31-9bf503ec4c0e",
    "player_id": "94d749cb-e13f-43d7-8f56-d470329208c2",
}


def evidence() -> dict[str, object]:
    return {"kind": "COLOR", "observed_color": "green", "confidence": 0.95}


def event(event_type: str = "VERIFY_SUCCESS") -> dict[str, object]:
    payloads: dict[str, dict[str, object]] = {
        "QUEST_STARTED": {"quest_id": IDS["quest_id"]},
        "QUEST_COMPLETED": {"quest_id": IDS["quest_id"]},
        "HINT_REQUESTED": {"quest_id": IDS["quest_id"]},
        "SKIPPED": {"quest_id": IDS["quest_id"]},
        "VERIFY_UNCERTAIN": {
            "quest_id": IDS["quest_id"],
            "evidence": evidence(),
        },
        "VERIFY_SUCCESS": {
            "quest_id": IDS["quest_id"],
            "evidence": evidence(),
        },
        "WORLD_UPDATED": {
            "quest_id": IDS["quest_id"],
            "world_event": "ADD_TREE",
        },
    }
    return {
        "schema_version": "1.0",
        **IDS,
        "type": event_type,
        "payload": payloads[event_type],
        "created_at": "2026-08-27T09:30:00Z",
    }


def validate(data: dict[str, object]) -> object:
    return QUEST_EVENT_ADAPTER.validate_json(json.dumps(data))


@pytest.mark.parametrize("event_type", [member.value for member in EventType])
def test_all_owner_approved_event_payloads_pass(event_type: str) -> None:
    assert validate(event(event_type)).type.value == event_type


@pytest.mark.parametrize(
    "created_at",
    ["2026-08-27T09:30:00", "2026-08-27T17:30:00+08:00"],
)
def test_created_at_rejects_naive_and_non_utc_values(created_at: str) -> None:
    data = event()
    data["created_at"] = created_at

    with pytest.raises(ValidationError):
        validate(data)


@pytest.mark.parametrize("id_field", ["event_id", "quest_id", "session_id", "player_id"])
def test_event_ids_reject_invalid_uuids(id_field: str) -> None:
    data = event()
    data[id_field] = "not-a-uuid"

    with pytest.raises(ValidationError):
        validate(data)


@pytest.mark.parametrize("field", ["raw_image", "base64", "video", "audio"])
def test_persistent_event_payload_rejects_raw_media(field: str) -> None:
    data = copy.deepcopy(event())
    data["payload"]["evidence"][field] = "forbidden"  # type: ignore[index]

    with pytest.raises(ValidationError):
        validate(data)


@pytest.mark.parametrize("field", ["metadata", "reason", "device_id", "session_id"])
def test_event_payload_rejects_unapproved_fields(field: str) -> None:
    data = event("QUEST_STARTED")
    data["payload"][field] = "forbidden"  # type: ignore[index]

    with pytest.raises(ValidationError):
        validate(data)


def test_event_type_rejects_a_payload_for_another_event() -> None:
    data = event("QUEST_STARTED")
    data["payload"] = event("VERIFY_SUCCESS")["payload"]

    with pytest.raises(ValidationError):
        validate(data)


def test_payload_quest_id_must_match_top_level_quest_id() -> None:
    data = event()
    data["payload"]["quest_id"] = "100e6ed5-a557-4813-beaa-20b5548b33d4"  # type: ignore[index]

    with pytest.raises(ValidationError):
        validate(data)


def test_event_rejects_unknown_schema_version() -> None:
    data = event()
    data["schema_version"] = "2.0"

    with pytest.raises(ValidationError):
        validate(data)
