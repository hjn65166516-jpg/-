from __future__ import annotations

import json

import pytest
from pydantic import ValidationError

from backend.app.domain.action import DEVICE_ACTION_ADAPTER
from backend.app.domain.enums import DeviceActionType


ACTION_ID = "a8d87f65-1544-41f4-bfd5-1b99abc98145"


def action(action_type: str) -> dict[str, object]:
    payloads: dict[str, dict[str, object]] = {
        "SHOW_QUEST": {"text": "找到一个绿色的东西"},
        "SHOW_VERIFYING": {"text": "正在看看这个绿色物体"},
        "SHOW_SUCCESS": {"text": "找到了"},
        "SHOW_HINT": {"text": "看看身边的植物"},
        "PLAY_TTS": {"text": "找到一个绿色的东西"},
        "LED_STATE": {"state": "SUCCESS"},
        "WORLD_REFRESH": {},
    }
    return {
        "schema_version": "1.0",
        "action_id": ACTION_ID,
        "type": action_type,
        "payload": payloads.get(action_type, {}),
    }


def validate(data: dict[str, object]) -> object:
    return DEVICE_ACTION_ADAPTER.validate_json(json.dumps(data, ensure_ascii=False))


@pytest.mark.parametrize("action_type", [member.value for member in DeviceActionType])
def test_all_seven_device_actions_accept_their_closed_payload(
    action_type: str,
) -> None:
    assert validate(action(action_type)).type.value == action_type


@pytest.mark.parametrize(
    "action_type",
    [
        "UNKNOWN",
        "CAPTURE_IMAGE",
        "ENTER_LOCAL_MODE",
        "SHOW_CLARIFY",
        "SHOW_SKIP",
    ],
)
def test_unknown_and_explicitly_excluded_actions_are_rejected(
    action_type: str,
) -> None:
    with pytest.raises(ValidationError):
        validate(action(action_type))


@pytest.mark.parametrize(
    "field",
    ["GPIO", "RGB", "brightness", "blink", "COM15", "BLE", "ROROLEE"],
)
def test_action_payload_rejects_implementation_fields(field: str) -> None:
    data = action("LED_STATE")
    data["payload"][field] = "forbidden"  # type: ignore[index]

    with pytest.raises(ValidationError):
        validate(data)


@pytest.mark.parametrize("action_type", ["SHOW_QUEST", "SHOW_SUCCESS", "PLAY_TTS"])
def test_text_action_rejects_blank_text(action_type: str) -> None:
    data = action(action_type)
    data["payload"] = {"text": "   "}

    with pytest.raises(ValidationError):
        validate(data)


def test_led_state_rejects_unknown_state() -> None:
    data = action("LED_STATE")
    data["payload"] = {"state": "BLINKING"}

    with pytest.raises(ValidationError):
        validate(data)


def test_world_refresh_payload_must_remain_empty() -> None:
    data = action("WORLD_REFRESH")
    data["payload"] = {"text": "refresh"}

    with pytest.raises(ValidationError):
        validate(data)


def test_action_type_and_payload_must_match() -> None:
    data = action("LED_STATE")
    data["payload"] = {"text": "success"}

    with pytest.raises(ValidationError):
        validate(data)


def test_action_rejects_invalid_uuid_and_schema_version() -> None:
    invalid_uuid = action("SHOW_QUEST")
    invalid_uuid["action_id"] = "not-a-uuid"
    invalid_version = action("SHOW_QUEST")
    invalid_version["schema_version"] = "2.0"

    with pytest.raises(ValidationError):
        validate(invalid_uuid)
    with pytest.raises(ValidationError):
        validate(invalid_version)
