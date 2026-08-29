"""TiDB Agent Stack personality-feedback adapter (DEV/DEMO, DEC-015).

Non-authoritative bridge-layer module. It requests short, child-friendly
personality feedback from the TiDB Agent Stack *after* the local
authoritative Application flow has already committed VERIFY_SUCCESS,
ADD_TREE, and world growth.

Hard guarantees
---------------
1. ``get_feedback`` **never raises**. Any transport error, timeout,
   parse failure, or validation rejection degrades to the fixed local
   fallback string.
2. Agent failure **never** rolls back local success, ADD_TREE, or world
   growth. The adapter has no reference to those subsystems.
3. The Agent Stack has **zero authority** over verification, rewards,
   game state, world state, or hardware.

The HTTP transport is injectable so unit tests never need ``httpx`` or
network access. Production uses :class:`HttpxPostJson`, which imports
``httpx`` locally (same pattern as ``serial_link`` → ``pyserial``).
"""

from __future__ import annotations

import json
import logging
import os
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any, Protocol

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

FALLBACK_FEEDBACK = "你找到绿色啦，我们的小世界长大了一点。"

FEEDBACK_MAX_LEN = 60      # characters (Chinese)
FEEDBACK_MIN_LEN = 4

# Default single-attempt timeout (seconds). No retry: fail fast to fallback.
DEFAULT_TIMEOUT = 5.0

# Session is lazily created and cached for this many seconds.
DEFAULT_SESSION_TTL = 300.0

# Patterns that must NOT appear in generated feedback. Every entry is a
# literal substring check against the agent output.
FORBIDDEN_SUBSTRINGS: frozenset[str] = frozenset(
    {
        # correctness framing
        "正确",
        "错误",
        "答对了",
        "答错了",
        # ability / trait judgement
        "聪明",
        "笨",
        "智力",
        "智商",
        "天赋",
        "能力强",
        # medical / clinical / diagnostic
        "诊断",
        "治疗",
        "康复",
        "心理",
        "行为问题",
        # pressure language
        "你必须",
        "你应该",
        "下次要",
        # exaggerated praise
        "太棒了",
        "完美",
        "天才",
    }
)

# Must contain at least one CJK Unified Ideograph (U+4E00..U+9FFF).
_CJK_START = 0x4E00
_CJK_END = 0x9FFF


# ---------------------------------------------------------------------------
# Dataclasses
# ---------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class AgentFeedbackRequest:
    """Minimal structured context sent *into* the adapter.

    Maps 1:1 to the Demo success payload.  ``result`` must be ``"SUCCESS"``
    because the adapter is called only after authoritative success.
    """

    quest_id: str       # e.g. "FIND_GREEN"
    result: str         # "SUCCESS"
    world_event: str    # "ADD_TREE"
    growth_level: int   # 1, 2, 3 ...


@dataclass(frozen=True, slots=True)
class AgentFeedbackResponse:
    """Guaranteed-valid feedback string + provenance."""

    feedback: str
    source: str          # "agent" or "fallback"


@dataclass(slots=True)
class AgentMemory:
    """Minimum non-media exploration memory (in-process, not persisted).

    Only the fields approved for the Demo.  No raw image, audio, face,
    emotion, or clinical profile is ever stored.
    """

    quest_id: str = "FIND_GREEN"
    completion_count: int = 0
    latest_success: str = ""          # ISO-8601 UTC, empty before first success
    world_growth_level: int = 0

    def record_success(self, growth_level: int) -> None:
        """Update memory *after* local authoritative success."""
        self.completion_count += 1
        self.latest_success = datetime.now(UTC).isoformat()
        self.world_growth_level = growth_level


# ---------------------------------------------------------------------------
# Exceptions
# ---------------------------------------------------------------------------


class AgentFeedbackError(Exception):
    """Internal adapter error.  Callers never see it — fallback is returned."""


# ---------------------------------------------------------------------------
# Injectable HTTP transport
# ---------------------------------------------------------------------------


class HttpPostFn(Protocol):
    """Callable shape for the injectable HTTP transport."""

    def __call__(
        self,
        *,
        url: str,
        headers: dict[str, str],
        body: dict[str, Any],
        timeout: float,
    ) -> dict[str, Any]:
        """POST JSON and return the parsed response body."""
        ...


class HttpxPostJson:
    """Default HTTP transport using httpx (local import, lazy)."""

    def __call__(
        self,
        *,
        url: str,
        headers: dict[str, str],
        body: dict[str, Any],
        timeout: float,
    ) -> dict[str, Any]:
        import httpx  # local import: bridge pattern (cf. serial_link → pyserial)

        response = httpx.post(
            url,
            headers=headers,
            json=body,
            timeout=timeout,
        )
        response.raise_for_status()
        return response.json()


# ---------------------------------------------------------------------------
# Adapter
# ---------------------------------------------------------------------------


@dataclass
class AgentFeedbackConfig:
    """Configuration loaded from environment or constructor parameters."""

    base_url: str = ""
    api_key: str = ""
    project_id: str = ""
    agent_id: str = ""
    timeout: float = DEFAULT_TIMEOUT
    session_ttl: float = DEFAULT_SESSION_TTL

    @classmethod
    def from_environment(
        cls, env: dict[str, str] | None = None
    ) -> "AgentFeedbackConfig":
        source = os.environ if env is None else env

        def _get(name: str) -> str:
            return source.get(name, "").strip()

        return cls(
            base_url=_get("AGENT_STACK_BASE_URL"),
            api_key=_get("AGENT_STACK_USER_API_KEY"),
            project_id=_get("AGENT_STACK_PROJECT_ID"),
            agent_id=_get("AGENT_STACK_AGENT_ID"),
        )


class AgentFeedbackAdapter:
    """Bridge-layer adapter for TiDB Agent Stack personality feedback.

    Usage after local authoritative success::

        adapter = AgentFeedbackAdapter.from_environment()
        response = adapter.get_feedback(
            AgentFeedbackRequest(
                quest_id="FIND_GREEN",
                result="SUCCESS",
                world_event="ADD_TREE",
                growth_level=memory.world_growth_level,
            )
        )
        # response.feedback is ALWAYS a valid string — agent or fallback.
    """

    def __init__(
        self,
        config: AgentFeedbackConfig | None = None,
        *,
        post_json: HttpPostFn | None = None,
    ) -> None:
        self._config = config or AgentFeedbackConfig.from_environment()
        self._post_json = post_json
        self._session_id: str | None = None
        self._session_created_at: float = 0.0

    # -- public API ---------------------------------------------------------

    def get_feedback(
        self, request: AgentFeedbackRequest
    ) -> AgentFeedbackResponse:
        """Return personality feedback or the fixed fallback.

        This method **never raises** and **never blocks** longer than
        ``timeout`` seconds (single attempt, no retry).
        """
        try:
            return self._try_agent_feedback(request)
        except Exception as exc:  # noqa: BLE001 — by design: any failure → fallback
            logger.warning("Agent feedback degraded to fallback: %s", exc)
            return AgentFeedbackResponse(
                feedback=FALLBACK_FEEDBACK,
                source="fallback",
            )

    # -- internal -----------------------------------------------------------

    def _try_agent_feedback(
        self, request: AgentFeedbackRequest
    ) -> AgentFeedbackResponse:
        if self._post_json is None:
            raise AgentFeedbackError("no HTTP transport configured")

        cfg = self._config
        if not cfg.base_url:
            raise AgentFeedbackError("AGENT_STACK_BASE_URL is empty")

        session_id = self._ensure_session()
        prompt = self._build_prompt(request)

        body: dict[str, Any] = {
            "project_id": cfg.project_id,
            "session_id": session_id,
            "text": prompt,
        }
        headers = self._headers()
        url = f"{cfg.base_url}/v1/agent/session/chat"

        raw = self._post_json(
            url=url,
            headers=headers,
            body=body,
            timeout=cfg.timeout,
        )
        feedback_text = self._extract_feedback(raw)
        validated = self._validate_feedback(feedback_text)

        return AgentFeedbackResponse(feedback=validated, source="agent")

    def _ensure_session(self) -> str:
        """Lazily create or reuse a cached Agent Stack session."""

        cfg = self._config
        now = time.monotonic()

        if (
            self._session_id is not None
            and (now - self._session_created_at) < cfg.session_ttl
        ):
            return self._session_id

        body: dict[str, Any] = {
            "project_id": cfg.project_id,
        }
        if cfg.agent_id:
            body["agent_id"] = cfg.agent_id

        raw = self._post_json(  # type: ignore[misc]
            url=f"{cfg.base_url}/v1/agent/session",
            headers=self._headers(),
            body=body,
            timeout=cfg.timeout,
        )

        session_id = self._extract_session_id(raw)
        self._session_id = session_id
        self._session_created_at = now
        return session_id

    def _build_prompt(self, request: AgentFeedbackRequest) -> str:
        """Construct the text prompt sent to the Agent.

        Kept deliberately simple and in Chinese.  The Agent is instructed
        to return exactly one short, low-pressure encouragement line.
        """
        return (
            f"任务 {request.quest_id} 完成，结果 {request.result}。"
            f"世界事件 {request.world_event}，成长等级 {request.growth_level}。"
            f"请回复一句简短、温暖、低压力的鼓励（不超过{FEEDBACK_MAX_LEN}字），"
            f"不要评价能力，不要说正确或错误。"
        )

    def _headers(self) -> dict[str, str]:
        h: dict[str, str] = {"Content-Type": "application/json"}
        if self._config.api_key:
            h["Authorization"] = f"Bearer {self._config.api_key}"
        return h

    # -- response parsing ---------------------------------------------------

    @staticmethod
    def _extract_session_id(raw: dict[str, Any]) -> str:
        # Support several common response shapes.
        for key in ("session_id", "sessionId", "id", "data"):
            value = raw.get(key)
            if isinstance(value, str) and value.strip():
                return value.strip()
            if isinstance(value, dict):
                nested = value.get("session_id") or value.get("sessionId") or value.get("id")
                if isinstance(nested, str) and nested.strip():
                    return nested.strip()
        raise AgentFeedbackError(f"cannot extract session_id from: {raw!r}")

    @staticmethod
    def _extract_feedback(raw: dict[str, Any]) -> str:
        """Extract the agent's reply text from the turn response.

        Supports common Agent Service response shapes:
        - ``{"reply": "..."}``
        - ``{"output": "..."}``
        - ``{"data": {"content": "..."}}``
        - ``{"answer": "..."}``
        """
        candidates: list[Any] = [
            raw.get("reply"),
            raw.get("output"),
            raw.get("answer"),
            raw.get("content"),
            raw.get("message"),
        ]
        for c in candidates:
            if isinstance(c, str) and c.strip():
                return c.strip()

        data = raw.get("data")
        if isinstance(data, dict):
            for key in ("content", "reply", "output", "answer", "message", "text"):
                value = data.get(key)
                if isinstance(value, str) and value.strip():
                    return value.strip()

        raise AgentFeedbackError(f"cannot extract feedback from response: {raw!r}")

    @staticmethod
    def _validate_feedback(text: str) -> str:
        """Strict validation of agent-generated feedback.

        Raises :class:`AgentFeedbackError` on any violation so the caller
        falls back to the fixed local string.
        """
        if not isinstance(text, str):
            raise AgentFeedbackError("feedback is not a string")

        text = text.strip()
        length = len(text)

        if not (FEEDBACK_MIN_LEN <= length <= FEEDBACK_MAX_LEN):
            raise AgentFeedbackError(
                f"feedback length {length} outside "
                f"{FEEDBACK_MIN_LEN}..{FEEDBACK_MAX_LEN}"
            )

        # Must contain at least one CJK ideograph.
        if not any(_CJK_START <= ord(ch) <= _CJK_END for ch in text):
            raise AgentFeedbackError("feedback contains no CJK ideograph")

        # Must not contain any forbidden substring.
        matched = [bad for bad in FORBIDDEN_SUBSTRINGS if bad in text]
        if matched:
            raise AgentFeedbackError(
                f"feedback contains forbidden pattern(s): {matched}"
            )

        return text
