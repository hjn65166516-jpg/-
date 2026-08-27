"""Closed V1 enumerations used by Wonder Quest domain contracts."""

from enum import StrEnum


class QuestType(StrEnum):
    FIND_COLOR = "FIND_COLOR"
    FIND_OBJECT = "FIND_OBJECT"
    FIND_PROPERTY = "FIND_PROPERTY"
    TELL_ME = "TELL_ME"
    TOGETHER = "TOGETHER"


class EvidenceModality(StrEnum):
    IMAGE = "IMAGE"
    VOICE = "VOICE"
    GUARDIAN_CONFIRM = "GUARDIAN_CONFIRM"


class VerificationMethod(StrEnum):
    LOCAL_COLOR = "LOCAL_COLOR"
    CLOUD_VISION = "CLOUD_VISION"
    VOICE_SEMANTIC = "VOICE_SEMANTIC"
    GUARDIAN_CONFIRM = "GUARDIAN_CONFIRM"


class VerifyStatus(StrEnum):
    SUCCESS = "SUCCESS"
    FAIL = "FAIL"
    UNCERTAIN = "UNCERTAIN"


class EvidenceKind(StrEnum):
    COLOR = "COLOR"
    SEMANTIC = "SEMANTIC"
    GUARDIAN_CONFIRM = "GUARDIAN_CONFIRM"


class InteractionType(StrEnum):
    SOLO = "SOLO"
    TOGETHER = "TOGETHER"


class WorldEvent(StrEnum):
    ADD_TREE = "ADD_TREE"


class EventType(StrEnum):
    QUEST_STARTED = "QUEST_STARTED"
    QUEST_COMPLETED = "QUEST_COMPLETED"
    HINT_REQUESTED = "HINT_REQUESTED"
    SKIPPED = "SKIPPED"
    VERIFY_UNCERTAIN = "VERIFY_UNCERTAIN"
    VERIFY_SUCCESS = "VERIFY_SUCCESS"
    WORLD_UPDATED = "WORLD_UPDATED"


class DeviceActionType(StrEnum):
    SHOW_QUEST = "SHOW_QUEST"
    SHOW_VERIFYING = "SHOW_VERIFYING"
    SHOW_SUCCESS = "SHOW_SUCCESS"
    SHOW_HINT = "SHOW_HINT"
    PLAY_TTS = "PLAY_TTS"
    LED_STATE = "LED_STATE"
    WORLD_REFRESH = "WORLD_REFRESH"


class LedState(StrEnum):
    IDLE = "IDLE"
    ACTIVE = "ACTIVE"
    SUCCESS = "SUCCESS"
    ERROR = "ERROR"

