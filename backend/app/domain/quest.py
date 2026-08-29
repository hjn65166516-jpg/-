"""Strict, versioned Quest discriminated union."""

from __future__ import annotations

from typing import Annotated, Literal, TypeAlias
from uuid import UUID

from pydantic import Field, TypeAdapter

from backend.app.domain.base import NonEmptyText, StrictDomainModel
from backend.app.domain.constants import SCHEMA_VERSION
from backend.app.domain.enums import (
    EvidenceModality,
    InteractionType,
    QuestType,
    VerificationMethod,
    WorldEvent,
)


class ColorTarget(StrictDomainModel):
    color: NonEmptyText


class ObjectTarget(StrictDomainModel):
    category: NonEmptyText


class PropertyTarget(StrictDomainModel):
    property: NonEmptyText


class TellMeTarget(StrictDomainModel):
    topic: NonEmptyText


class TogetherTarget(StrictDomainModel):
    activity: NonEmptyText


class EvidenceRequirement(StrictDomainModel):
    modality: EvidenceModality


class FindColorEvidenceRequirement(StrictDomainModel):
    modality: Literal[EvidenceModality.IMAGE]


class VerificationPlan(StrictDomainModel):
    primary: VerificationMethod
    fallback: VerificationMethod | None = None


class FindColorVerificationPlan(StrictDomainModel):
    primary: Literal[VerificationMethod.LOCAL_COLOR]
    fallback: Literal[VerificationMethod.CLOUD_VISION]


class Presentation(StrictDomainModel):
    text: NonEmptyText


class Reward(StrictDomainModel):
    world_event: Literal[WorldEvent.ADD_TREE]


class QuestBase(StrictDomainModel):
    schema_version: Literal[SCHEMA_VERSION]
    quest_id: UUID
    evidence: EvidenceRequirement
    verification: VerificationPlan
    interaction: InteractionType
    environment: NonEmptyText
    difficulty: Annotated[int, Field(ge=1, le=5)]
    presentation: Presentation
    reward: Reward


class FindColorQuest(QuestBase):
    quest_type: Literal[QuestType.FIND_COLOR]
    target: ColorTarget
    evidence: FindColorEvidenceRequirement
    verification: FindColorVerificationPlan


class FindObjectQuest(QuestBase):
    quest_type: Literal[QuestType.FIND_OBJECT]
    target: ObjectTarget


class FindPropertyQuest(QuestBase):
    quest_type: Literal[QuestType.FIND_PROPERTY]
    target: PropertyTarget


class TellMeQuest(QuestBase):
    quest_type: Literal[QuestType.TELL_ME]
    target: TellMeTarget


class TogetherQuest(QuestBase):
    quest_type: Literal[QuestType.TOGETHER]
    target: TogetherTarget


Quest: TypeAlias = Annotated[
    FindColorQuest
    | FindObjectQuest
    | FindPropertyQuest
    | TellMeQuest
    | TogetherQuest,
    Field(discriminator="quest_type"),
]

QUEST_ADAPTER = TypeAdapter(Quest)

