"""Closed semantic DeviceAction union."""

from __future__ import annotations

from typing import Annotated, Literal, TypeAlias
from uuid import UUID

from pydantic import Field, TypeAdapter

from backend.app.domain.base import NonEmptyText, StrictDomainModel
from backend.app.domain.constants import SCHEMA_VERSION
from backend.app.domain.enums import DeviceActionType, LedState


class ShowQuestPayload(StrictDomainModel):
    text: NonEmptyText


class ShowVerifyingPayload(StrictDomainModel):
    text: NonEmptyText


class ShowSuccessPayload(StrictDomainModel):
    text: NonEmptyText


class ShowHintPayload(StrictDomainModel):
    text: NonEmptyText


class PlayTtsPayload(StrictDomainModel):
    text: NonEmptyText


class LedStatePayload(StrictDomainModel):
    state: LedState


class WorldRefreshPayload(StrictDomainModel):
    pass


class DeviceActionBase(StrictDomainModel):
    schema_version: Literal[SCHEMA_VERSION]
    action_id: UUID


class ShowQuestAction(DeviceActionBase):
    type: Literal[DeviceActionType.SHOW_QUEST]
    payload: ShowQuestPayload


class ShowVerifyingAction(DeviceActionBase):
    type: Literal[DeviceActionType.SHOW_VERIFYING]
    payload: ShowVerifyingPayload


class ShowSuccessAction(DeviceActionBase):
    type: Literal[DeviceActionType.SHOW_SUCCESS]
    payload: ShowSuccessPayload


class ShowHintAction(DeviceActionBase):
    type: Literal[DeviceActionType.SHOW_HINT]
    payload: ShowHintPayload


class PlayTtsAction(DeviceActionBase):
    type: Literal[DeviceActionType.PLAY_TTS]
    payload: PlayTtsPayload


class LedStateAction(DeviceActionBase):
    type: Literal[DeviceActionType.LED_STATE]
    payload: LedStatePayload


class WorldRefreshAction(DeviceActionBase):
    type: Literal[DeviceActionType.WORLD_REFRESH]
    payload: WorldRefreshPayload


DeviceAction: TypeAlias = Annotated[
    ShowQuestAction
    | ShowVerifyingAction
    | ShowSuccessAction
    | ShowHintAction
    | PlayTtsAction
    | LedStateAction
    | WorldRefreshAction,
    Field(discriminator="type"),
]

DEVICE_ACTION_ADAPTER = TypeAdapter(DeviceAction)

