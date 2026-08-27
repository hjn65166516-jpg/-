"""Deterministic application orchestration for the canonical FIND_GREEN slice."""

from __future__ import annotations

from collections.abc import Sequence
from datetime import UTC, datetime
from uuid import UUID, uuid4

from backend.app.application.ports.device_transport import DeviceTransport
from backend.app.application.ports.quest_provider import QuestProviderPort
from backend.app.application.ports.verifier import VerifierPort
from backend.app.application.ports.world_repository import WorldRepositoryPort
from backend.app.domain.action import (
    ShowQuestAction,
    ShowQuestPayload,
    ShowSuccessAction,
    ShowSuccessPayload,
    WorldRefreshAction,
    WorldRefreshPayload,
)
from backend.app.domain.constants import SCHEMA_VERSION
from backend.app.domain.enums import (
    DeviceActionType,
    EventType,
    VerificationMethod,
    VerifyStatus,
)
from backend.app.domain.event import (
    QuestEvent,
    VerifySuccessEvent,
    VerifySuccessPayload,
    VerifyUncertainEvent,
    VerifyUncertainPayload,
    WorldUpdatedEvent,
    WorldUpdatedPayload,
)
from backend.app.domain.evidence import ColorEvidence
from backend.app.domain.quest import FindColorQuest
from backend.app.domain.verify import VerifyResult


FIND_GREEN_SUCCESS_TEXT = "你找到绿色啦！"


class FindGreenScopeError(ValueError):
    """Raised when a Quest is outside the Owner-approved TASK-004 slice."""


class FindGreenVerificationContractError(ValueError):
    """Raised when a Verifier result cannot govern this canonical slice."""


class FindGreenApplicationService:
    """Coordinate the canonical FIND_GREEN flow through accepted Ports.

    Event appends and DeviceActions are awaited sequentially. The two success
    events are intentionally non-atomic: this service provides no transaction,
    compensation, retry, or cross-call idempotency semantics.
    """

    def __init__(
        self,
        *,
        quest_provider: QuestProviderPort,
        device_transport: DeviceTransport,
        verifier: VerifierPort,
        world_repository: WorldRepositoryPort,
    ) -> None:
        self._quest_provider = quest_provider
        self._device_transport = device_transport
        self._verifier = verifier
        self._world_repository = world_repository

    async def present_quest(
        self,
        history: Sequence[QuestEvent],
    ) -> FindColorQuest:
        """Publish exactly one Owner-approved canonical FIND_GREEN Quest."""

        quest = await self._quest_provider.provide_quest(history)
        self._require_canonical_quest(quest)

        await self._device_transport.send_action(
            ShowQuestAction(
                schema_version=SCHEMA_VERSION,
                action_id=uuid4(),
                type=DeviceActionType.SHOW_QUEST,
                payload=ShowQuestPayload(text=quest.presentation.text),
            )
        )
        return quest

    async def verify_evidence(
        self,
        quest: FindColorQuest,
        evidence: ColorEvidence,
        *,
        session_id: UUID,
        player_id: UUID,
    ) -> VerifyResult:
        """Map one Verifier result to the fixed TASK-004 side-effect sequence."""

        self._require_canonical_quest(quest)
        result = await self._verifier.verify(quest, evidence)
        self._require_accepted_result(quest, result)

        if result.status is VerifyStatus.SUCCESS:
            await self._append_verify_success(
                quest=quest,
                result=result,
                session_id=session_id,
                player_id=player_id,
            )
            await self._append_world_updated(
                quest=quest,
                session_id=session_id,
                player_id=player_id,
            )
            await self._device_transport.send_action(
                ShowSuccessAction(
                    schema_version=SCHEMA_VERSION,
                    action_id=uuid4(),
                    type=DeviceActionType.SHOW_SUCCESS,
                    payload=ShowSuccessPayload(text=FIND_GREEN_SUCCESS_TEXT),
                )
            )
            await self._device_transport.send_action(
                WorldRefreshAction(
                    schema_version=SCHEMA_VERSION,
                    action_id=uuid4(),
                    type=DeviceActionType.WORLD_REFRESH,
                    payload=WorldRefreshPayload(),
                )
            )
        elif result.status is VerifyStatus.UNCERTAIN:
            await self._append_verify_uncertain(
                quest=quest,
                result=result,
                session_id=session_id,
                player_id=player_id,
            )

        return result

    @staticmethod
    def _require_canonical_quest(quest: object) -> None:
        if type(quest) is not FindColorQuest or quest.target.color != "green":
            raise FindGreenScopeError(
                "TASK-004 permits only FIND_COLOR with target.color exactly 'green'"
            )

    @staticmethod
    def _require_accepted_result(
        quest: FindColorQuest,
        result: VerifyResult,
    ) -> None:
        if result.quest_id != quest.quest_id:
            raise FindGreenVerificationContractError(
                "VerifyResult.quest_id must match the canonical Quest"
            )
        if result.method is not VerificationMethod.LOCAL_COLOR:
            raise FindGreenVerificationContractError(
                "TASK-004 accepts only LOCAL_COLOR verification results"
            )

    async def _append_verify_success(
        self,
        *,
        quest: FindColorQuest,
        result: VerifyResult,
        session_id: UUID,
        player_id: UUID,
    ) -> None:
        await self._world_repository.append_event(
            VerifySuccessEvent(
                schema_version=SCHEMA_VERSION,
                event_id=uuid4(),
                quest_id=quest.quest_id,
                session_id=session_id,
                player_id=player_id,
                created_at=datetime.now(UTC),
                type=EventType.VERIFY_SUCCESS,
                payload=VerifySuccessPayload(
                    quest_id=quest.quest_id,
                    evidence=result.evidence,
                ),
            )
        )

    async def _append_world_updated(
        self,
        *,
        quest: FindColorQuest,
        session_id: UUID,
        player_id: UUID,
    ) -> None:
        await self._world_repository.append_event(
            WorldUpdatedEvent(
                schema_version=SCHEMA_VERSION,
                event_id=uuid4(),
                quest_id=quest.quest_id,
                session_id=session_id,
                player_id=player_id,
                created_at=datetime.now(UTC),
                type=EventType.WORLD_UPDATED,
                payload=WorldUpdatedPayload(
                    quest_id=quest.quest_id,
                    world_event=quest.reward.world_event,
                ),
            )
        )

    async def _append_verify_uncertain(
        self,
        *,
        quest: FindColorQuest,
        result: VerifyResult,
        session_id: UUID,
        player_id: UUID,
    ) -> None:
        await self._world_repository.append_event(
            VerifyUncertainEvent(
                schema_version=SCHEMA_VERSION,
                event_id=uuid4(),
                quest_id=quest.quest_id,
                session_id=session_id,
                player_id=player_id,
                created_at=datetime.now(UTC),
                type=EventType.VERIFY_UNCERTAIN,
                payload=VerifyUncertainPayload(
                    quest_id=quest.quest_id,
                    evidence=result.evidence,
                ),
            )
        )
