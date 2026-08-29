from __future__ import annotations

import json

import pytest
from pydantic import ValidationError

from backend.app.domain.evidence import DERIVED_EVIDENCE_ADAPTER


@pytest.mark.parametrize(
    "evidence",
    [
        {"kind": "COLOR", "observed_color": "green", "confidence": 0.95},
        {"kind": "COLOR", "observed_color": "green", "confidence": None},
        {"kind": "SEMANTIC", "labels": ["toy"], "confidence": 0.8},
        {"kind": "GUARDIAN_CONFIRM", "confirmed": True},
    ],
)
def test_owner_approved_derived_evidence_shapes_pass(
    evidence: dict[str, object]
) -> None:
    assert DERIVED_EVIDENCE_ADAPTER.validate_json(json.dumps(evidence))


@pytest.mark.parametrize(
    "forbidden_field",
    [
        "image",
        "image_url",
        "base64",
        "video",
        "audio",
        "audio_url",
        "bytes",
        "file_path",
        "uri",
        "raw_media",
        "metadata",
    ],
)
def test_raw_media_and_arbitrary_fields_are_rejected(
    forbidden_field: str,
) -> None:
    evidence = {
        "kind": "COLOR",
        "observed_color": "green",
        "confidence": 0.9,
        forbidden_field: "forbidden",
    }

    with pytest.raises(ValidationError):
        DERIVED_EVIDENCE_ADAPTER.validate_json(json.dumps(evidence))


@pytest.mark.parametrize("confidence", [-0.01, 1.01, "0.5", float("nan"), float("inf")])
def test_invalid_confidence_is_rejected(confidence: object) -> None:
    evidence = {
        "kind": "COLOR",
        "observed_color": "green",
        "confidence": confidence,
    }

    with pytest.raises(ValidationError):
        DERIVED_EVIDENCE_ADAPTER.validate_json(json.dumps(evidence))


@pytest.mark.parametrize("labels", [[], [""], ["   "]])
def test_semantic_labels_must_be_a_non_empty_list_of_non_empty_strings(
    labels: list[str],
) -> None:
    evidence = {"kind": "SEMANTIC", "labels": labels, "confidence": None}

    with pytest.raises(ValidationError):
        DERIVED_EVIDENCE_ADAPTER.validate_json(json.dumps(evidence))

