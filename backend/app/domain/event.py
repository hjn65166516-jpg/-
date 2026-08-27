"""Closed QuestEvent union and event payload contracts."""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Annotated, Literal, TypeAlias
from uuid import UUID

from pydantic import Field, TypeAdapter, field_validator, model_validator

from backend.app.domain.base import StrictDomainModel
from backend.app.domain.constants import SCHEMA_VERSION
from backend.app.domain.enums import EventType, WorldEvent
from backend.app.domain.evidence import DerivedEvidence


class QuestStartedPayload(StrictDomainModel):
    quest_id: UUID


class QuestCompletedPayload(StrictDomainModel):
    quest_id: UUID


class HintRequestedPayload(StrictDomainModel):
    quest_id: UUID


class SkippedPayload(StrictDomainModel):
    quest_id: UUID


class VerifyUncertainPayload(StrictDomainModel):
    quest_id: UUID
    evidence: DerivedEvidence


class VerifySuccessPayload(StrictDomainModel):
    quest_id: UUID
    evidence: DerivedEvidence


class WorldUpdatedPayload(StrictDomainModel):
    quest_id: UUID
    world_event: Literal[WorldEvent.ADD_TREE]


class QuestEventBase(StrictDomainModel):
    schema_version: Literal[SCHEMA_VERSION]
    event_id: UUID
    quest_id: UUID
    session_id: UUID
    player_id: UUID
    created_at: datetime

    @field_validator("created_at")
    @classmethod
    def require_utc_datetime(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("created_at must be timezone-aware UTC")
        if value.utcoffset() != timedelta(0):
            raise ValueError("created_at must use UTC offset +00:00")
        return value

    @model_validator(mode="after")
    def require_matching_payload_quest_id(self) -> "QuestEventBase":
        payload = getattr(self, "payload", None)
        if payload is not None and payload.quest_id != self.quest_id:
            raise ValueError("payload.quest_id must match quest_id")
        return self


class QuestStartedEvent(QuestEventBase):
    type: Literal[EventType.QUEST_STARTED]
    payload: QuestStartedPayload


class QuestCompletedEvent(QuestEventBase):
    type: Literal[EventType.QUEST_COMPLETED]
    payload: QuestCompletedPayload


class HintRequestedEvent(QuestEventBase):
    type: Literal[EventType.HINT_REQUESTED]
    payload: HintRequestedPayload


class SkippedEvent(QuestEventBase):
    type: Literal[EventType.SKIPPED]
    payload: SkippedPayload


class VerifyUncertainEvent(QuestEventBase):
    type: Literal[EventType.VERIFY_UNCERTAIN]
    payload: VerifyUncertainPayload


class VerifySuccessEvent(QuestEventBase):
    type: Literal[EventType.VERIFY_SUCCESS]
    payload: VerifySuccessPayload


class WorldUpdatedEvent(QuestEventBase):
    type: Literal[EventType.WORLD_UPDATED]
    payload: WorldUpdatedPayload


EventPayload: TypeAlias = (
    QuestStartedPayload
    | QuestCompletedPayload
    | HintRequestedPayload
    | SkippedPayload
    | VerifyUncertainPayload
    | VerifySuccessPayload
    | WorldUpdatedPayload
)

QuestEvent: TypeAlias = Annotated[
    QuestStartedEvent
    | QuestCompletedEvent
    | HintRequestedEvent
    | SkippedEvent
    | VerifyUncertainEvent
    | VerifySuccessEvent
    | WorldUpdatedEvent,
    Field(discriminator="type"),
]

QUEST_EVENT_ADAPTER = TypeAdapter(QuestEvent)
