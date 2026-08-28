"""Unit tests for the TASK-007 Phase 1 JSONL protocol contract (bridge side).

These mirror the deterministic rules implemented independently in
firmware/task007_fast_demo (protocol.c). They run without hardware and
without pyserial.
"""

from __future__ import annotations

import json

import pytest

from bridge.wq_bridge import protocol


VALID_COMMAND = '{"type":"START_FIND_GREEN","request_id":"demo-0001"}'


class TestRequestIdBounds:
    def test_accepts_min_and_max_length(self):
        assert protocol.validate_request_id("a") == "a"
        assert protocol.validate_request_id("x" * 64) == "x" * 64

    @pytest.mark.parametrize(
        "bad",
        [
            "",
            "x" * 65,
            "has space",
            'has"quote',
            "has\\backslash",
            "中文id",
            "tab\tid",
        ],
    )
    def test_rejects_out_of_bounds(self, bad):
        with pytest.raises(protocol.ProtocolError) as excinfo:
            protocol.validate_request_id(bad)
        assert excinfo.value.code == protocol.ERROR_BAD_REQUEST_ID

    def test_rejects_non_string(self):
        with pytest.raises(protocol.ProtocolError):
            protocol.validate_request_id(1234)


class TestEncode:
    def test_single_line_closed_shape(self):
        line = protocol.encode_start_find_green("demo-0001")
        assert "\n" not in line
        document = json.loads(line)
        assert document == {
            "type": "START_FIND_GREEN",
            "request_id": "demo-0001",
        }

    def test_deterministic(self):
        assert protocol.encode_start_find_green("demo-0001") == VALID_COMMAND

    def test_rejects_bad_request_id(self):
        with pytest.raises(protocol.ProtocolError):
            protocol.encode_start_find_green("bad id")


class TestParseCommandMirror:
    def test_accepts_valid_command(self):
        command = protocol.parse_command(VALID_COMMAND)
        assert command == {"type": "START_FIND_GREEN", "request_id": "demo-0001"}

    def test_rejects_malformed_json(self):
        with pytest.raises(protocol.ProtocolError) as excinfo:
            protocol.parse_command("{this is not json")
        assert excinfo.value.code == protocol.ERROR_MALFORMED_JSON

    def test_rejects_non_object(self):
        with pytest.raises(protocol.ProtocolError) as excinfo:
            protocol.parse_command("[1,2,3]")
        assert excinfo.value.code == protocol.ERROR_MALFORMED_JSON

    def test_rejects_unknown_type_without_execution(self):
        with pytest.raises(protocol.ProtocolError) as excinfo:
            protocol.parse_command('{"type":"OPEN_DOOR","request_id":"evil-1"}')
        assert excinfo.value.code == protocol.ERROR_UNKNOWN_TYPE

    def test_rejects_unknown_member(self):
        with pytest.raises(protocol.ProtocolError) as excinfo:
            protocol.parse_command(
                '{"type":"START_FIND_GREEN","request_id":"ok","extra":1}'
            )
        assert excinfo.value.code == protocol.ERROR_MALFORMED_JSON

    def test_rejects_missing_member(self):
        with pytest.raises(protocol.ProtocolError):
            protocol.parse_command('{"type":"START_FIND_GREEN"}')

    def test_rejects_oversized_line(self):
        line = '{"type":"START_FIND_GREEN","request_id":"' + "x" * 300 + '"}'
        with pytest.raises(protocol.ProtocolError) as excinfo:
            protocol.parse_command(line)
        assert excinfo.value.code == protocol.ERROR_OVERSIZE

    def test_rejects_empty_request_id(self):
        with pytest.raises(protocol.ProtocolError) as excinfo:
            protocol.parse_command('{"type":"START_FIND_GREEN","request_id":""}')
        assert excinfo.value.code == protocol.ERROR_BAD_REQUEST_ID

    def test_free_form_text_is_never_a_command(self):
        with pytest.raises(protocol.ProtocolError):
            protocol.parse_command("find a green thing and show it")


class TestDeviceResponses:
    def test_validate_ack_exact(self):
        protocol.validate_ack(
            {"type": "ACK", "request_id": "r1", "status": "accepted"}, "r1"
        )

    def test_ack_mismatch_fails_closed(self):
        with pytest.raises(protocol.ProtocolError):
            protocol.validate_ack(
                {"type": "ACK", "request_id": "other", "status": "accepted"}, "r1"
            )

    def test_quest_started_returns_start_count(self):
        count = protocol.validate_quest_started(
            {
                "type": "QUEST_STARTED",
                "request_id": "r1",
                "quest": "FIND_GREEN",
                "start_count": 1,
            },
            "r1",
        )
        assert count == 1

    def test_quest_started_rejects_wrong_quest(self):
        with pytest.raises(protocol.ProtocolError):
            protocol.validate_quest_started(
                {
                    "type": "QUEST_STARTED",
                    "request_id": "r1",
                    "quest": "FIND_RED",
                    "start_count": 1,
                },
                "r1",
            )

    def test_error_code_must_be_closed(self):
        assert protocol.validate_error(
            {"type": "ERROR", "request_id": None, "code": "MALFORMED_JSON"}
        ) == "MALFORMED_JSON"
        with pytest.raises(protocol.ProtocolError):
            protocol.validate_error(
                {"type": "ERROR", "request_id": None, "code": "INVENTED"}
            )

    def test_parse_device_line_rejects_non_json(self):
        with pytest.raises(protocol.ProtocolError):
            protocol.parse_device_line("I (28) boot: ROM...")
