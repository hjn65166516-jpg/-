from __future__ import annotations

import copy
import json
from pathlib import Path

import pytest
from pydantic import ValidationError

from backend.app.domain.enums import QuestType
from backend.app.domain.quest import QUEST_ADAPTER, FindColorQuest


FIXTURE_PATH = Path(__file__).parents[1] / "fixtures" / "find_green.json"


def canonical_quest() -> dict[str, object]:
    return json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))


def validate_json(data: dict[str, object]) -> object:
    return QUEST_ADAPTER.validate_json(json.dumps(data, ensure_ascii=False))


def test_find_green_canonical_fixture_passes() -> None:
    quest = QUEST_ADAPTER.validate_json(FIXTURE_PATH.read_text(encoding="utf-8"))

    assert isinstance(quest, FindColorQuest)
    assert quest.quest_type is QuestType.FIND_COLOR
    assert quest.target.color == "green"


@pytest.mark.parametrize(
    ("quest_type", "target"),
    [
        ("FIND_COLOR", {"color": "green"}),
        ("FIND_OBJECT", {"category": "toy"}),
        ("FIND_PROPERTY", {"property": "round"}),
        ("TELL_ME", {"topic": "favorite toy"}),
        ("TOGETHER", {"activity": "show a parent"}),
    ],
)
def test_all_locked_quest_variants_accept_their_own_target(
    quest_type: str, target: dict[str, str]
) -> None:
    data = canonical_quest()
    data["quest_type"] = quest_type
    data["target"] = target

    assert validate_json(data).quest_type.value == quest_type


@pytest.mark.parametrize(
    ("quest_type", "wrong_target"),
    [
        ("FIND_OBJECT", {"color": "green"}),
        ("FIND_COLOR", {"category": "toy"}),
    ],
)
def test_cross_type_targets_are_rejected(
    quest_type: str, wrong_target: dict[str, str]
) -> None:
    data = canonical_quest()
    data["quest_type"] = quest_type
    data["target"] = wrong_target

    with pytest.raises(ValidationError):
        validate_json(data)


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("evidence", {"modality": "VOICE"}),
        (
            "verification",
            {"primary": "CLOUD_VISION", "fallback": "LOCAL_COLOR"},
        ),
        (
            "verification",
            {"primary": "LOCAL_COLOR", "fallback": None},
        ),
    ],
)
def test_find_color_verification_contract_is_fixed(
    field: str, value: object
) -> None:
    data = canonical_quest()
    data[field] = value

    with pytest.raises(ValidationError):
        validate_json(data)


def test_find_color_fallback_field_is_required() -> None:
    data = canonical_quest()
    del data["verification"]["fallback"]  # type: ignore[index]

    with pytest.raises(ValidationError):
        validate_json(data)


def test_unknown_quest_type_is_rejected() -> None:
    data = canonical_quest()
    data["quest_type"] = "FIND_TEMPERATURE"

    with pytest.raises(ValidationError):
        validate_json(data)


@pytest.mark.parametrize("difficulty", [0, 6])
def test_difficulty_outside_one_to_five_is_rejected(difficulty: int) -> None:
    data = canonical_quest()
    data["difficulty"] = difficulty

    with pytest.raises(ValidationError):
        validate_json(data)


@pytest.mark.parametrize("text", ["", "   "])
def test_blank_presentation_text_is_rejected(text: str) -> None:
    data = canonical_quest()
    data["presentation"] = {"text": text}

    with pytest.raises(ValidationError):
        validate_json(data)


def test_missing_presentation_text_is_rejected() -> None:
    data = canonical_quest()
    data["presentation"] = {}

    with pytest.raises(ValidationError):
        validate_json(data)


def test_missing_reward_is_rejected() -> None:
    data = canonical_quest()
    del data["reward"]

    with pytest.raises(ValidationError):
        validate_json(data)


def test_reward_v1_only_accepts_add_tree() -> None:
    data = canonical_quest()
    data["reward"] = {"world_event": "ADD_FLOWER"}

    with pytest.raises(ValidationError):
        validate_json(data)


@pytest.mark.parametrize("location", ["top", "target", "reward"])
def test_unknown_fields_are_rejected_at_every_quest_level(location: str) -> None:
    data = copy.deepcopy(canonical_quest())
    if location == "top":
        data["unexpected"] = True
    else:
        data[location]["unexpected"] = True  # type: ignore[index]

    with pytest.raises(ValidationError):
        validate_json(data)


def test_unknown_schema_version_is_rejected() -> None:
    data = canonical_quest()
    data["schema_version"] = "2.0"

    with pytest.raises(ValidationError):
        validate_json(data)


@pytest.mark.parametrize(
    ("field", "value"),
    [("interaction", "GROUP"), ("environment", "   ")],
)
def test_interaction_and_environment_constraints_are_enforced(
    field: str, value: str
) -> None:
    data = canonical_quest()
    data[field] = value

    with pytest.raises(ValidationError):
        validate_json(data)


def test_strict_python_boundary_does_not_coerce_uuid_or_enum_strings() -> None:
    with pytest.raises(ValidationError):
        QUEST_ADAPTER.validate_python(canonical_quest())

