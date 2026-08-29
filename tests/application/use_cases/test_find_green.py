from __future__ import annotations

import asyncio
from collections.abc import Sequence
from uuid import UUID

import pytest

from backend.app.application.use_cases import (
    FIND_GREEN_SUCCESS_TEXT,
    FindGreenApplicationService,
    FindGreenScopeError,
    FindGreenVerificationContractError,
)
from backend.app.domain import DerivedEvidence, DeviceAction, Quest, QuestEvent
from backend.app.domain.action import ShowQuestAction, ShowSuccessAction, WorldRefreshAction
from backend.app.domain.constants import SCHEMA_VERSION
from backend.app.domain.enums import (
    DeviceActionType,
    EventType,
    EvidenceKind,
    EvidenceModality,
    InteractionType,
    QuestType,
    VerificationMethod,
    VerifyStatus,
    WorldEvent,
)
from backend.app.domain.event import (
    VerifySuccessEvent,
    VerifyUncertainEvent,
    WorldUpdatedEvent,
)
from backend.app.domain.evidence import ColorEvidence
from backend.app.domain.quest import (
    ColorTarget,
    EvidenceRequirement,
    FindColorEvidenceRequirement,
    FindColorQuest,
    FindColorVerificationPlan,
    FindObjectQuest,
    ObjectTarget,
    Presentation,
    Reward,
    VerificationPlan,
)
from backend.app.domain.verify import VerifyResult


QUEST_ID = UUID("3f6111d8-16b1-4c39-b7c3-e9219fe9a6b4")
OTHER_QUEST_ID = UUID("0b730e31-6db0-4a77-a0bf-b10a194263c9")
SESSION_ID = UUID("b65fc536-52d1-4924-b8cc-91b77be728c2")
PLAYER_ID = UUID("5a71aafa-4173-412b-861b-19e53625f973")


def run(coroutine: object) -> object:
    return asyncio.run(coroutine)


def make_find_color_quest(color: str = "green") -> FindColorQuest:
    return FindColorQuest(
        schema_version=SCHEMA_VERSION,
        quest_id=QUEST_ID,
        quest_type=QuestType.FIND_COLOR,
        target=ColorTarget(color=color),
        evidence=FindColorEvidenceRequirement(modality=EvidenceModality.IMAGE),
        verification=FindColorVerificationPlan(
            primary=VerificationMethod.LOCAL_COLOR,
            fallback=VerificationMethod.CLOUD_VISION,
        ),
        interaction=InteractionType.SOLO,
        environment="home",
        difficulty=1,
        presentation=Presentation(text="找到一个绿色的东西"),
        reward=Reward(world_event=WorldEvent.ADD_TREE),
    )


def make_find_object_quest() -> FindObjectQuest:
    return FindObjectQuest(
        schema_version=SCHEMA_VERSION,
        quest_id=OTHER_QUEST_ID,
        quest_type=QuestType.FIND_OBJECT,
        target=ObjectTarget(category="ball"),
        evidence=EvidenceRequirement(modality=EvidenceModality.IMAGE),
        verification=VerificationPlan(
            primary=VerificationMethod.CLOUD_VISION,
            fallback=None,
        ),
        interaction=InteractionType.SOLO,
        environment="home",
        difficulty=1,
        presentation=Presentation(text="Find a ball"),
        reward=Reward(world_event=WorldEvent.ADD_TREE),
    )


def make_evidence(observed_color: str = "green") -> ColorEvidence:
    return ColorEvidence(
        kind=EvidenceKind.COLOR,
        observed_color=observed_color,
        confidence=0.95,
    )


def make_result(
    *,
    status: VerifyStatus,
    evidence: DerivedEvidence,
    quest_id: UUID = QUEST_ID,
    method: VerificationMethod = VerificationMethod.LOCAL_COLOR,
) -> VerifyResult:
    return VerifyResult(
        schema_version=SCHEMA_VERSION,
        quest_id=quest_id,
        status=status,
        method=method,
        confidence=0.95,
        evidence=evidence,
    )


class RecordingQuestProvider:
    def __init__(
        self,
        quest: Quest,
        trace: list[str],
        *,
        error: Exception | None = None,
    ) -> None:
        self.quest = quest
        self.trace = trace
        self.error = error
        self.calls = 0
        self.histories: list[Sequence[QuestEvent]] = []

    async def provide_quest(self, history: Sequence[QuestEvent]) -> Quest:
        self.calls += 1
        self.histories.append(history)
        self.trace.append("provide_quest")
        if self.error is not None:
            raise self.error
        return self.quest


class RecordingVerifier:
    def __init__(
        self,
        result: VerifyResult,
        trace: list[str],
        *,
        error: Exception | None = None,
    ) -> None:
        self.result = result
        self.trace = trace
        self.error = error
        self.calls = 0
        self.inputs: list[tuple[Quest, DerivedEvidence]] = []

    async def verify(
        self,
        quest: Quest,
        evidence: DerivedEvidence,
    ) -> VerifyResult:
        self.calls += 1
        self.inputs.append((quest, evidence))
        self.trace.append("verify")
        if self.error is not None:
            raise self.error
        return self.result


class RecordingWorldRepository:
    def __init__(
        self,
        trace: list[str],
        *,
        fail_on_call: int | None = None,
        error: Exception | None = None,
    ) -> None:
        self.trace = trace
        self.fail_on_call = fail_on_call
        self.error = error or RuntimeError("repository failure")
        self.calls = 0
        self.attempted_events: list[QuestEvent] = []
        self.events: list[QuestEvent] = []

    async def append_event(self, event: QuestEvent) -> None:
        self.calls += 1
        self.attempted_events.append(event)
        self.trace.append(f"append:{event.type.value}")
        if self.calls == self.fail_on_call:
            raise self.error
        self.events.append(event)


class RecordingDeviceTransport:
    def __init__(
        self,
        trace: list[str],
        *,
        fail_on_type: DeviceActionType | None = None,
        error: Exception | None = None,
    ) -> None:
        self.trace = trace
        self.fail_on_type = fail_on_type
        self.error = error or RuntimeError("device failure")
        self.attempted_actions: list[DeviceAction] = []
        self.actions: list[DeviceAction] = []

    async def send_action(self, action: DeviceAction) -> None:
        self.attempted_actions.append(action)
        self.trace.append(f"send:{action.type.value}")
        if action.type is self.fail_on_type:
            raise self.error
        self.actions.append(action)


def make_service(
    *,
    quest: Quest | None = None,
    result: VerifyResult | None = None,
    trace: list[str] | None = None,
    provider_error: Exception | None = None,
    verifier_error: Exception | None = None,
    repository_fail_on_call: int | None = None,
    repository_error: Exception | None = None,
    device_fail_on_type: DeviceActionType | None = None,
    device_error: Exception | None = None,
) -> tuple[
    FindGreenApplicationService,
    RecordingQuestProvider,
    RecordingVerifier,
    RecordingWorldRepository,
    RecordingDeviceTransport,
    list[str],
]:
    call_trace = trace if trace is not None else []
    canonical_quest = quest or make_find_color_quest()
    evidence = make_evidence()
    verify_result = result or make_result(
        status=VerifyStatus.SUCCESS,
        evidence=evidence,
        quest_id=canonical_quest.quest_id,
    )
    provider = RecordingQuestProvider(
        canonical_quest,
        call_trace,
        error=provider_error,
    )
    verifier = RecordingVerifier(
        verify_result,
        call_trace,
        error=verifier_error,
    )
    repository = RecordingWorldRepository(
        call_trace,
        fail_on_call=repository_fail_on_call,
        error=repository_error,
    )
    device = RecordingDeviceTransport(
        call_trace,
        fail_on_type=device_fail_on_type,
        error=device_error,
    )
    service = FindGreenApplicationService(
        quest_provider=provider,
        device_transport=device,
        verifier=verifier,
        world_repository=repository,
    )
    return service, provider, verifier, repository, device, call_trace


def verify(
    service: FindGreenApplicationService,
    quest: FindColorQuest,
    evidence: ColorEvidence,
) -> VerifyResult:
    result = run(
        service.verify_evidence(
            quest,
            evidence,
            session_id=SESSION_ID,
            player_id=PLAYER_ID,
        )
    )
    assert isinstance(result, VerifyResult)
    return result


def test_present_quest_calls_provider_once_and_sends_one_show_quest() -> None:
    quest = make_find_color_quest()
    service, provider, _, repository, device, trace = make_service(quest=quest)

    returned = run(service.present_quest(()))

    assert returned is quest
    assert provider.calls == 1
    assert provider.histories == [()]
    assert repository.events == []
    assert trace == ["provide_quest", "send:SHOW_QUEST"]
    assert len(device.actions) == 1
    assert isinstance(device.actions[0], ShowQuestAction)
    assert device.actions[0].payload.text == quest.presentation.text


@pytest.mark.parametrize(
    "quest",
    [
        make_find_color_quest("red"),
        make_find_color_quest("Green"),
        make_find_object_quest(),
    ],
    ids=["wrong-color", "wrong-case", "wrong-quest-type"],
)
def test_present_quest_rejects_noncanonical_quest_before_device_action(
    quest: Quest,
) -> None:
    service, provider, _, _, device, trace = make_service(quest=quest)

    with pytest.raises(FindGreenScopeError):
        run(service.present_quest(()))

    assert provider.calls == 1
    assert device.attempted_actions == []
    assert trace == ["provide_quest"]


def test_present_quest_propagates_provider_exception_without_device_call() -> None:
    error = RuntimeError("provider stopped")
    service, provider, _, _, device, trace = make_service(provider_error=error)

    with pytest.raises(RuntimeError) as raised:
        run(service.present_quest(()))

    assert raised.value is error
    assert provider.calls == 1
    assert device.attempted_actions == []
    assert trace == ["provide_quest"]


def test_present_quest_propagates_device_exception_without_retry() -> None:
    error = RuntimeError("display stopped")
    service, provider, _, _, device, trace = make_service(
        device_fail_on_type=DeviceActionType.SHOW_QUEST,
        device_error=error,
    )

    with pytest.raises(RuntimeError) as raised:
        run(service.present_quest(()))

    assert raised.value is error
    assert provider.calls == 1
    assert len(device.attempted_actions) == 1
    assert device.actions == []
    assert trace == ["provide_quest", "send:SHOW_QUEST"]


def test_success_uses_verifier_authority_and_preserves_exact_order() -> None:
    quest = make_find_color_quest()
    evidence = make_evidence("blue")
    result = make_result(status=VerifyStatus.SUCCESS, evidence=evidence)
    service, provider, verifier, repository, device, trace = make_service(
        quest=quest,
        result=result,
    )

    presented = run(service.present_quest(()))
    returned = verify(service, presented, evidence)

    assert returned is result
    assert provider.calls == 1
    assert verifier.calls == 1
    assert verifier.inputs == [(quest, evidence)]
    assert trace == [
        "provide_quest",
        "send:SHOW_QUEST",
        "verify",
        "append:VERIFY_SUCCESS",
        "append:WORLD_UPDATED",
        "send:SHOW_SUCCESS",
        "send:WORLD_REFRESH",
    ]

    assert len(repository.events) == 2
    verify_event, world_event = repository.events
    assert isinstance(verify_event, VerifySuccessEvent)
    assert verify_event.payload.evidence == evidence
    assert isinstance(world_event, WorldUpdatedEvent)
    assert world_event.payload.world_event is WorldEvent.ADD_TREE
    assert sum(
        isinstance(event, WorldUpdatedEvent)
        and event.payload.world_event is WorldEvent.ADD_TREE
        for event in repository.events
    ) == 1
    assert all(event.session_id == SESSION_ID for event in repository.events)
    assert all(event.player_id == PLAYER_ID for event in repository.events)
    assert all(event.created_at.utcoffset().total_seconds() == 0 for event in repository.events)

    assert [action.type for action in device.actions] == [
        DeviceActionType.SHOW_QUEST,
        DeviceActionType.SHOW_SUCCESS,
        DeviceActionType.WORLD_REFRESH,
    ]
    success_action = device.actions[1]
    assert isinstance(success_action, ShowSuccessAction)
    assert success_action.payload.text == "你找到绿色啦！"
    assert success_action.payload.text == FIND_GREEN_SUCCESS_TEXT
    assert isinstance(device.actions[2], WorldRefreshAction)


def test_verify_rejects_mismatched_result_quest_id_before_side_effects() -> None:
    quest = make_find_color_quest()
    evidence = make_evidence()
    result = make_result(
        status=VerifyStatus.SUCCESS,
        evidence=evidence,
        quest_id=OTHER_QUEST_ID,
    )
    service, _, verifier, repository, device, trace = make_service(result=result)

    with pytest.raises(FindGreenVerificationContractError):
        verify(service, quest, evidence)

    assert verifier.calls == 1
    assert repository.attempted_events == []
    assert device.attempted_actions == []
    assert trace == ["verify"]


def test_verify_rejects_non_local_method_before_side_effects() -> None:
    quest = make_find_color_quest()
    evidence = make_evidence()
    result = make_result(
        status=VerifyStatus.SUCCESS,
        evidence=evidence,
        method=VerificationMethod.CLOUD_VISION,
    )
    service, _, verifier, repository, device, trace = make_service(result=result)

    with pytest.raises(FindGreenVerificationContractError):
        verify(service, quest, evidence)

    assert verifier.calls == 1
    assert repository.attempted_events == []
    assert device.attempted_actions == []
    assert trace == ["verify"]


def test_uncertain_appends_only_verify_uncertain() -> None:
    quest = make_find_color_quest()
    evidence = make_evidence()
    result = make_result(status=VerifyStatus.UNCERTAIN, evidence=evidence)
    service, _, verifier, repository, device, trace = make_service(result=result)

    returned = verify(service, quest, evidence)

    assert returned is result
    assert verifier.calls == 1
    assert trace == ["verify", "append:VERIFY_UNCERTAIN"]
    assert len(repository.events) == 1
    assert isinstance(repository.events[0], VerifyUncertainEvent)
    assert repository.events[0].payload.evidence == evidence
    assert device.attempted_actions == []


def test_fail_returns_without_events_or_actions() -> None:
    quest = make_find_color_quest()
    evidence = make_evidence()
    result = make_result(status=VerifyStatus.FAIL, evidence=evidence)
    service, _, verifier, repository, device, trace = make_service(result=result)

    returned = verify(service, quest, evidence)

    assert returned is result
    assert verifier.calls == 1
    assert trace == ["verify"]
    assert repository.attempted_events == []
    assert device.attempted_actions == []


def test_verifier_exception_stops_before_all_side_effects() -> None:
    quest = make_find_color_quest()
    evidence = make_evidence()
    error = RuntimeError("verification stopped")
    service, _, verifier, repository, device, trace = make_service(
        verifier_error=error
    )

    with pytest.raises(RuntimeError) as raised:
        verify(service, quest, evidence)

    assert raised.value is error
    assert verifier.calls == 1
    assert repository.attempted_events == []
    assert device.attempted_actions == []
    assert trace == ["verify"]


def test_first_append_exception_stops_without_retry_or_continuation() -> None:
    quest = make_find_color_quest()
    evidence = make_evidence()
    error = RuntimeError("first append stopped")
    service, _, _, repository, device, trace = make_service(
        repository_fail_on_call=1,
        repository_error=error,
    )

    with pytest.raises(RuntimeError) as raised:
        verify(service, quest, evidence)

    assert raised.value is error
    assert repository.calls == 1
    assert repository.events == []
    assert device.attempted_actions == []
    assert trace == ["verify", "append:VERIFY_SUCCESS"]


def test_second_append_exception_exposes_non_atomic_partial_commit() -> None:
    quest = make_find_color_quest()
    evidence = make_evidence()
    error = RuntimeError("world append stopped")
    service, _, _, repository, device, trace = make_service(
        repository_fail_on_call=2,
        repository_error=error,
    )

    with pytest.raises(RuntimeError) as raised:
        verify(service, quest, evidence)

    assert raised.value is error
    assert repository.calls == 2
    assert len(repository.events) == 1
    assert isinstance(repository.events[0], VerifySuccessEvent)
    assert device.attempted_actions == []
    assert trace == [
        "verify",
        "append:VERIFY_SUCCESS",
        "append:WORLD_UPDATED",
    ]


def test_show_success_exception_stops_before_world_refresh_without_retry() -> None:
    quest = make_find_color_quest()
    evidence = make_evidence()
    error = RuntimeError("success display stopped")
    service, _, _, repository, device, trace = make_service(
        device_fail_on_type=DeviceActionType.SHOW_SUCCESS,
        device_error=error,
    )

    with pytest.raises(RuntimeError) as raised:
        verify(service, quest, evidence)

    assert raised.value is error
    assert len(repository.events) == 2
    assert [action.type for action in device.attempted_actions] == [
        DeviceActionType.SHOW_SUCCESS
    ]
    assert device.actions == []
    assert trace == [
        "verify",
        "append:VERIFY_SUCCESS",
        "append:WORLD_UPDATED",
        "send:SHOW_SUCCESS",
    ]


def test_world_refresh_exception_is_propagated_without_retry() -> None:
    quest = make_find_color_quest()
    evidence = make_evidence()
    error = RuntimeError("refresh stopped")
    service, _, _, repository, device, trace = make_service(
        device_fail_on_type=DeviceActionType.WORLD_REFRESH,
        device_error=error,
    )

    with pytest.raises(RuntimeError) as raised:
        verify(service, quest, evidence)

    assert raised.value is error
    assert len(repository.events) == 2
    assert [action.type for action in device.attempted_actions] == [
        DeviceActionType.SHOW_SUCCESS,
        DeviceActionType.WORLD_REFRESH,
    ]
    assert [action.type for action in device.actions] == [
        DeviceActionType.SHOW_SUCCESS
    ]
    assert trace == [
        "verify",
        "append:VERIFY_SUCCESS",
        "append:WORLD_UPDATED",
        "send:SHOW_SUCCESS",
        "send:WORLD_REFRESH",
    ]
