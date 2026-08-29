"""Derived-only evidence contracts with no raw-media escape hatch."""

from __future__ import annotations

from typing import Annotated, Literal, TypeAlias

from pydantic import Field, TypeAdapter

from backend.app.domain.base import Confidence, NonEmptyText, StrictDomainModel
from backend.app.domain.enums import EvidenceKind


class ColorEvidence(StrictDomainModel):
    kind: Literal[EvidenceKind.COLOR]
    observed_color: NonEmptyText
    confidence: Confidence | None


class SemanticEvidence(StrictDomainModel):
    kind: Literal[EvidenceKind.SEMANTIC]
    labels: Annotated[list[NonEmptyText], Field(min_length=1)]
    confidence: Confidence | None


class GuardianConfirmEvidence(StrictDomainModel):
    kind: Literal[EvidenceKind.GUARDIAN_CONFIRM]
    confirmed: bool


DerivedEvidence: TypeAlias = Annotated[
    ColorEvidence | SemanticEvidence | GuardianConfirmEvidence,
    Field(discriminator="kind"),
]

DERIVED_EVIDENCE_ADAPTER = TypeAdapter(DerivedEvidence)

