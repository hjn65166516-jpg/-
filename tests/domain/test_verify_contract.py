from __future__ import annotations

import copy
import json

import pytest
from pydantic import ValidationError

from backend.app.domain.enums import VerificationMethod
from backend.app.domain.verify import VerifyResult


def valid_verify_result() -> dict[str, object]:
    return {
        "schema_version": "1.0",
        "quest_id": "3f6111d8-16b1-4c39-b7c3-e9219fe9a6b4",
        "status": "SUCCESS",
        "method": "LOCAL_COLOR",
        "confidence": 0.95,
        "evidence": {
            "kind": "COLOR",
            "observed_color": "green",
            "confidence": 0.95,
        },
    }


def validate(data: dict[str, object]) -> VerifyResult:
    return VerifyResult.model_validate_json(json.dumps(data))


def test_valid_verify_result_passes_with_enum_method() -> None:
    result = validate(valid_verify_result())

    assert result.method is VerificationMethod.LOCAL_COLOR


def test_free_string_verification_method_is_rejected() -> None:
    data = valid_verify_result()
    data["method"] = "CAMERA_OR_EDGE"

    with pytest.raises(ValidationError):
        validate(data)


@pytest.mark.parametrize("field", ["raw_image", "base64", "video", "audio"])
def test_verify_evidence_rejects_raw_media_fields(field: str) -> None:
    data = copy.deepcopy(valid_verify_result())
    data["evidence"][field] = "forbidden"  # type: ignore[index]

    with pytest.raises(ValidationError):
        validate(data)


@pytest.mark.parametrize("confidence", [-1.0, 1.1, "0.5", float("nan"), float("inf")])
def test_verify_confidence_rejects_invalid_values(confidence: object) -> None:
    data = valid_verify_result()
    data["confidence"] = confidence

    with pytest.raises(ValidationError):
        validate(data)


def test_verify_result_rejects_unknown_schema_version() -> None:
    data = valid_verify_result()
    data["schema_version"] = "1.1"

    with pytest.raises(ValidationError):
        validate(data)


def test_verify_result_rejects_invalid_quest_uuid() -> None:
    data = valid_verify_result()
    data["quest_id"] = "not-a-uuid"

    with pytest.raises(ValidationError):
        validate(data)

