"""Unit tests for the TiDB Agent Stack personality-feedback adapter.

All tests use an injectable fake HTTP transport — no network, no httpx.
Every test verifies the hard guarantee: ``get_feedback`` never raises and
Agent failure degrades to the fixed local fallback without rollback.
"""

from __future__ import annotations

import json
from typing import Any

import pytest

from bridge.wq_bridge.agent_feedback import (
    FALLBACK_FEEDBACK,
    FEEDBACK_MAX_LEN,
    FEEDBACK_MIN_LEN,
    FORBIDDEN_SUBSTRINGS,
    AgentFeedbackAdapter,
    AgentFeedbackConfig,
    AgentFeedbackError,
    AgentFeedbackRequest,
    AgentFeedbackResponse,
    AgentMemory,
)

# ---------------------------------------------------------------------------
# Fakes
# ---------------------------------------------------------------------------


class FakeHttpPost:
    """Records calls and returns canned responses or raises."""

    def __init__(
        self,
        *,
        session_response: dict[str, Any] | None = None,
        turn_response: dict[str, Any] | None = None,
        session_raises: Exception | None = None,
        turn_raises: Exception | None = None,
    ) -> None:
        # `is None` check: an empty dict {} is a valid (malformed) response,
        # not a signal to use the default.
        self._session_response = (
            session_response if session_response is not None else {"session_id": "sess-123"}
        )
        self._turn_response = (
            turn_response if turn_response is not None else {"reply": "你找到绿色啦，小树长大了一点。"}
        )
        self._session_raises = session_raises
        self._turn_raises = turn_raises
        self.calls: list[dict[str, Any]] = []

    def __call__(
        self,
        *,
        url: str,
        headers: dict[str, str],
        body: dict[str, Any],
        timeout: float,
    ) -> dict[str, Any]:
        self.calls.append(
            {"url": url, "headers": dict(headers), "body": body, "timeout": timeout}
        )
        if "/session" in url and "chat" not in url:
            if self._session_raises:
                raise self._session_raises
            return self._session_response
        if self._turn_raises:
            raise self._turn_raises
        return self._turn_response


def _config(**overrides: Any) -> AgentFeedbackConfig:
    defaults: dict[str, Any] = dict(
        base_url="https://agent-stack.example.com",
        api_key="test-key",
        project_id="proj-1",
        agent_id="agent-1",
        timeout=5.0,
        session_ttl=300.0,
    )
    defaults.update(overrides)
    return AgentFeedbackConfig(**defaults)


def _request() -> AgentFeedbackRequest:
    return AgentFeedbackRequest(
        quest_id="FIND_GREEN",
        result="SUCCESS",
        world_event="ADD_TREE",
        growth_level=1,
    )


# ---------------------------------------------------------------------------
# Hard guarantee: get_feedback never raises
# ---------------------------------------------------------------------------


class TestFallbackGuarantee:
    """Agent failure must always degrade to the fixed fallback."""

    def test_no_transport_configured_returns_fallback(self) -> None:
        adapter = AgentFeedbackAdapter(_config())
        resp = adapter.get_feedback(_request())

        assert resp.feedback == FALLBACK_FEEDBACK
        assert resp.source == "fallback"

    def test_empty_base_url_returns_fallback(self) -> None:
        adapter = AgentFeedbackAdapter(
            _config(base_url=""),
            post_json=FakeHttpPost(),
        )
        resp = adapter.get_feedback(_request())

        assert resp.source == "fallback"
        assert resp.feedback == FALLBACK_FEEDBACK

    def test_session_creation_http_error_returns_fallback(self) -> None:
        fake = FakeHttpPost(session_raises=ConnectionError("network down"))
        adapter = AgentFeedbackAdapter(_config(), post_json=fake)
        resp = adapter.get_feedback(_request())

        assert resp.source == "fallback"
        assert resp.feedback == FALLBACK_FEEDBACK

    def test_turn_http_error_returns_fallback(self) -> None:
        fake = FakeHttpPost(turn_raises=ConnectionError("timeout"))
        adapter = AgentFeedbackAdapter(_config(), post_json=fake)
        resp = adapter.get_feedback(_request())

        assert resp.source == "fallback"
        assert resp.feedback == FALLBACK_FEEDBACK

    def test_transport_raises_generic_exception_returns_fallback(self) -> None:
        fake = FakeHttpPost(session_raises=RuntimeError("unexpected"))
        adapter = AgentFeedbackAdapter(_config(), post_json=fake)
        resp = adapter.get_feedback(_request())

        assert resp.source == "fallback"

    @pytest.mark.parametrize(
        "malformed",
        [
            {},
            {"unexpected": 42},
            {"data": None},
            {"data": "not a dict"},
            {"reply": 12345},
            {"reply": ""},
            {"reply": "   "},
        ],
    )
    def test_malformed_turn_response_returns_fallback(
        self, malformed: dict[str, Any]
    ) -> None:
        fake = FakeHttpPost(turn_response=malformed)
        adapter = AgentFeedbackAdapter(_config(), post_json=fake)
        resp = adapter.get_feedback(_request())

        assert resp.source == "fallback"
        assert resp.feedback == FALLBACK_FEEDBACK

    def test_malformed_session_response_returns_fallback(self) -> None:
        fake = FakeHttpPost(session_response={"no_id_here": True})
        adapter = AgentFeedbackAdapter(_config(), post_json=fake)
        resp = adapter.get_feedback(_request())

        assert resp.source == "fallback"


# ---------------------------------------------------------------------------
# Happy path
# ---------------------------------------------------------------------------


class TestHappyPath:
    def test_returns_agent_feedback_on_success(self) -> None:
        good = "你找到绿色啦，小树长大了一点。"
        fake = FakeHttpPost(turn_response={"reply": good})
        adapter = AgentFeedbackAdapter(_config(), post_json=fake)

        resp = adapter.get_feedback(_request())

        assert resp.feedback == good
        assert resp.source == "agent"

    def test_extracts_from_data_content(self) -> None:
        good = "绿色被你找到啦，世界长高了一点点。"
        fake = FakeHttpPost(
            turn_response={"data": {"content": good}},
        )
        adapter = AgentFeedbackAdapter(_config(), post_json=fake)

        resp = adapter.get_feedback(_request())
        assert resp.feedback == good
        assert resp.source == "agent"

    def test_extracts_from_output_field(self) -> None:
        good = "找到绿色啦，我们一起种了一棵小树。"
        fake = FakeHttpPost(turn_response={"output": good})
        adapter = AgentFeedbackAdapter(_config(), post_json=fake)
        resp = adapter.get_feedback(_request())
        assert resp.source == "agent"

    def test_prompt_contains_quest_context(self) -> None:
        fake = FakeHttpPost()
        adapter = AgentFeedbackAdapter(_config(), post_json=fake)
        adapter.get_feedback(_request())

        turn_call = [c for c in fake.calls if "chat" in c["url"]][0]
        prompt: str = turn_call["body"]["text"]
        assert "FIND_GREEN" in prompt
        assert "SUCCESS" in prompt
        assert "ADD_TREE" in prompt

    def test_authorization_header_sent(self) -> None:
        fake = FakeHttpPost()
        adapter = AgentFeedbackAdapter(_config(), post_json=fake)
        adapter.get_feedback(_request())

        for call in fake.calls:
            assert call["headers"]["Authorization"] == "Bearer test-key"
            assert call["headers"]["Content-Type"] == "application/json"

    def test_timeout_forwarded(self) -> None:
        fake = FakeHttpPost()
        adapter = AgentFeedbackAdapter(
            _config(timeout=3.5), post_json=fake
        )
        adapter.get_feedback(_request())

        for call in fake.calls:
            assert call["timeout"] == 3.5


# ---------------------------------------------------------------------------
# Session strategy
# ---------------------------------------------------------------------------


class TestSessionStrategy:
    def test_creates_session_once_then_reuses(self) -> None:
        fake = FakeHttpPost()
        adapter = AgentFeedbackAdapter(_config(), post_json=fake)

        adapter.get_feedback(_request())
        adapter.get_feedback(_request())
        adapter.get_feedback(_request())

        session_calls = [c for c in fake.calls if "chat" not in c["url"]]
        turn_calls = [c for c in fake.calls if "chat" in c["url"]]
        assert len(session_calls) == 1
        assert len(turn_calls) == 3

    def test_recreates_session_after_ttl_expiry(self) -> None:
        fake = FakeHttpPost()
        adapter = AgentFeedbackAdapter(
            _config(session_ttl=0.0),
            post_json=fake,
        )

        adapter.get_feedback(_request())
        adapter.get_feedback(_request())

        session_calls = [c for c in fake.calls if "chat" not in c["url"]]
        assert len(session_calls) == 2

    def test_session_body_includes_project_and_agent(self) -> None:
        fake = FakeHttpPost()
        adapter = AgentFeedbackAdapter(_config(), post_json=fake)
        adapter.get_feedback(_request())

        session_call = [c for c in fake.calls if "chat" not in c["url"]][0]
        assert session_call["body"]["project_id"] == "proj-1"
        assert session_call["body"]["agent_id"] == "agent-1"


# ---------------------------------------------------------------------------
# Feedback validation
# ---------------------------------------------------------------------------


class TestFeedbackValidation:
    @pytest.mark.parametrize(
        "forbidden",
        sorted(FORBIDDEN_SUBSTRINGS),
    )
    def test_forbidden_substring_triggers_fallback(
        self, forbidden: str
    ) -> None:
        fake = FakeHttpPost(
            turn_response={"reply": f"你{forbidden}啦，继续加油。"},
        )
        adapter = AgentFeedbackAdapter(_config(), post_json=fake)
        resp = adapter.get_feedback(_request())

        assert resp.source == "fallback"

    def test_pure_ascii_rejected(self) -> None:
        fake = FakeHttpPost(turn_response={"reply": "good job keep going"})
        adapter = AgentFeedbackAdapter(_config(), post_json=fake)
        resp = adapter.get_feedback(_request())
        assert resp.source == "fallback"

    def test_too_long_rejected(self) -> None:
        long_text = "你找到绿色啦" + "太" * FEEDBACK_MAX_LEN
        fake = FakeHttpPost(turn_response={"reply": long_text})
        adapter = AgentFeedbackAdapter(_config(), post_json=fake)
        resp = adapter.get_feedback(_request())
        assert resp.source == "fallback"

    def test_too_short_rejected(self) -> None:
        fake = FakeHttpPost(turn_response={"reply": "好"})
        adapter = AgentFeedbackAdapter(_config(), post_json=fake)
        resp = adapter.get_feedback(_request())
        assert resp.source == "fallback"

    def test_valid_feedback_at_min_length_accepted(self) -> None:
        # 4 CJK chars — minimum acceptable
        fake = FakeHttpPost(turn_response={"reply": "你找到啦。"})
        adapter = AgentFeedbackAdapter(_config(), post_json=fake)
        resp = adapter.get_feedback(_request())
        assert resp.source == "agent"

    def test_whitespace_is_stripped(self) -> None:
        good = "你找到绿色啦，小树长大了一点。"
        fake = FakeHttpPost(turn_response={"reply": f"  {good}  \n"})
        adapter = AgentFeedbackAdapter(_config(), post_json=fake)
        resp = adapter.get_feedback(_request())
        assert resp.feedback == good


# ---------------------------------------------------------------------------
# AgentMemory
# ---------------------------------------------------------------------------


class TestAgentMemory:
    def test_initial_state(self) -> None:
        mem = AgentMemory()
        assert mem.quest_id == "FIND_GREEN"
        assert mem.completion_count == 0
        assert mem.latest_success == ""
        assert mem.world_growth_level == 0

    def test_record_success_increments_counter_and_level(self) -> None:
        mem = AgentMemory()
        mem.record_success(growth_level=1)
        assert mem.completion_count == 1
        assert mem.world_growth_level == 1
        assert mem.latest_success != ""

        mem.record_success(growth_level=2)
        assert mem.completion_count == 2
        assert mem.world_growth_level == 2

    def test_latest_success_is_iso_format(self) -> None:
        mem = AgentMemory()
        mem.record_success(growth_level=1)
        # Should be parseable as ISO-8601
        from datetime import datetime

        parsed = datetime.fromisoformat(mem.latest_success)
        assert parsed.tzinfo is not None  # UTC aware


# ---------------------------------------------------------------------------
# Config from environment
# ---------------------------------------------------------------------------


class TestConfigFromEnv:
    def test_loads_from_env_dict(self) -> None:
        cfg = AgentFeedbackConfig.from_environment(
            {
                "AGENT_STACK_BASE_URL": "https://foo.bar",
                "AGENT_STACK_USER_API_KEY": "secret",
                "AGENT_STACK_PROJECT_ID": "p-9",
                "AGENT_STACK_AGENT_ID": "a-2",
            }
        )
        assert cfg.base_url == "https://foo.bar"
        assert cfg.api_key == "secret"
        assert cfg.project_id == "p-9"
        assert cfg.agent_id == "a-2"

    def test_defaults_when_env_absent(self) -> None:
        cfg = AgentFeedbackConfig.from_environment({})
        assert cfg.base_url == ""
        assert cfg.api_key == ""
        assert cfg.timeout == 5.0

    def test_strips_whitespace(self) -> None:
        cfg = AgentFeedbackConfig.from_environment(
            {"AGENT_STACK_BASE_URL": "  https://x.y  "}
        )
        assert cfg.base_url == "https://x.y"


# ---------------------------------------------------------------------------
# Dataclass contracts
# ---------------------------------------------------------------------------


class testDataclassContracts:
    def test_request_is_frozen(self) -> None:
        req = _request()
        with pytest.raises(Exception):
            req.quest_id = "OTHER"  # type: ignore[misc]

    def test_response_is_frozen(self) -> None:
        resp = AgentFeedbackResponse(feedback="test", source="agent")
        with pytest.raises(Exception):
            resp.feedback = "other"  # type: ignore[misc]
