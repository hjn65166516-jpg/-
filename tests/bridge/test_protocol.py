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
    def test_get_ready_single_line_closed_shape(self):
        line = protocol.encode_get_ready()
        assert line == '{"type":"GET_READY"}'
        assert "\n" not in line
        assert protocol.parse_command(line) == {"type": "GET_READY"}

    def test_get_ready_encoding_is_repeatable(self):
        assert protocol.encode_get_ready() == protocol.encode_get_ready()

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
    def test_accepts_repeated_get_ready(self):
        line = '{"type":"GET_READY"}'
        assert protocol.parse_command(line) == {"type": "GET_READY"}
        assert protocol.parse_command(line) == {"type": "GET_READY"}

    def test_get_ready_rejects_extra_field(self):
        with pytest.raises(protocol.ProtocolError) as excinfo:
            protocol.parse_command('{"type":"GET_READY","extra":1}')
        assert excinfo.value.code == protocol.ERROR_MALFORMED_JSON

    def test_get_ready_rejects_request_id_as_extra_field(self):
        with pytest.raises(protocol.ProtocolError) as excinfo:
            protocol.parse_command('{"type":"GET_READY","request_id":"x"}')
        assert excinfo.value.code == protocol.ERROR_MALFORMED_JSON

    def test_rejects_missing_type(self):
        with pytest.raises(protocol.ProtocolError) as excinfo:
            protocol.parse_command('{"request_id":"x"}')
        assert excinfo.value.code == protocol.ERROR_MALFORMED_JSON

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


class TestPhase2BDiagnostics:
    @staticmethod
    def camera_color_diag_message():
        return {
            "type": "CAMERA_COLOR_DIAG",
            "count": 1,
            "order": "A_BE",
            "sample_count": 3600,
            "avg_r": 12,
            "avg_g": 180,
            "avg_b": 20,
            "max_r": 80,
            "max_g": 255,
            "max_b": 90,
            "min_r": 0,
            "min_g": 72,
            "min_b": 0,
            "pass_count": 3000,
            "reject_g_low": 100,
            "reject_gr_delta": 200,
            "reject_gb_delta": 150,
            "reject_spread": 80,
            "reject_gr_ratio": 210,
            "reject_gb_ratio": 160,
        }

    def test_camera_color_diag_is_closed_and_bounded(self):
        message = self.camera_color_diag_message()
        assert protocol.validate_camera_color_diag(message) == message
        encoded = json.dumps(message, separators=(",", ":")) + "\n"
        assert len(encoded.encode("utf-8")) <= 512

    def test_camera_color_diag_worst_case_fits_writer_bound(self):
        message = self.camera_color_diag_message()
        message["count"] = protocol.UINT32_MAX
        for channel in ("r", "g", "b"):
            message[f"min_{channel}"] = 255
            message[f"avg_{channel}"] = 255
            message[f"max_{channel}"] = 255
        for field in (
            "pass_count",
            "reject_g_low",
            "reject_gr_delta",
            "reject_gb_delta",
            "reject_spread",
            "reject_gr_ratio",
            "reject_gb_ratio",
        ):
            message[field] = 3600
        assert protocol.validate_camera_color_diag(message) == message
        encoded = json.dumps(message, separators=(",", ":")) + "\n"
        assert len(encoded.encode("utf-8")) <= 512

    @pytest.mark.parametrize(
        "change",
        [
            {"order": "INVENTED"},
            {"sample_count": 3599},
            {"avg_g": 256},
            {"min_g": 181},
            {"pass_count": 3601},
            {"reject_g_low": -1},
            {"raw_pixels": [0x07E0]},
            {"explanation": "free form forbidden"},
        ],
    )
    def test_camera_color_diag_rejects_invalid_or_extra_fields(self, change):
        message = self.camera_color_diag_message()
        message.update(change)
        with pytest.raises(protocol.ProtocolError):
            protocol.validate_camera_color_diag(message)

    @pytest.mark.parametrize(
        ("result", "ratio"),
        [("SUCCESS", 4321), ("FAIL", 321), ("UNCERTAIN", 1234)],
    )
    def test_verify_result_closed_enum(self, result, ratio):
        assert protocol.validate_verify_result(
            {
                "type": "VERIFY_RESULT",
                "count": 1,
                "quest": "FIND_GREEN",
                "result": result,
                "green_ratio_bp": ratio,
            }
        ) == (result, ratio, 1)

    @pytest.mark.parametrize("ratio", [0, 800, 801, 2499, 2500, 10000])
    def test_verify_result_ratio_bounds(self, ratio):
        result = "FAIL" if ratio <= 800 else (
            "SUCCESS" if ratio >= 2500 else "UNCERTAIN"
        )
        assert protocol.validate_verify_result(
            {
                "type": "VERIFY_RESULT",
                "count": 7,
                "quest": "FIND_GREEN",
                "result": result,
                "green_ratio_bp": ratio,
            }
        ) == (result, ratio, 7)

    @pytest.mark.parametrize(
        "change",
        [
            {"result": "MAYBE"},
            {"green_ratio_bp": -1},
            {"green_ratio_bp": 10001},
            {"green_ratio_bp": True},
            {"quest": "FIND_RED"},
            {"count": 0},
            {"count": True},
            {"explanation": "free form is forbidden"},
            {"pixels": [0x07E0]},
        ],
    )
    def test_verify_result_rejects_invalid_or_extra_fields(self, change):
        message = {
            "type": "VERIFY_RESULT",
            "count": 1,
            "quest": "FIND_GREEN",
            "result": "SUCCESS",
            "green_ratio_bp": 4321,
        }
        message.update(change)
        with pytest.raises(protocol.ProtocolError):
            protocol.validate_verify_result(message)

    @pytest.mark.parametrize(
        ("result", "ratio"),
        [("SUCCESS", 0), ("FAIL", 2500), ("UNCERTAIN", 800)],
    )
    def test_verify_result_rejects_threshold_mismatch(self, result, ratio):
        with pytest.raises(protocol.ProtocolError):
            protocol.validate_verify_result(
                {
                    "type": "VERIFY_RESULT",
                    "count": 1,
                    "quest": "FIND_GREEN",
                    "result": result,
                    "green_ratio_bp": ratio,
                }
            )

    def test_verify_error_is_distinct_and_closed(self):
        assert protocol.validate_verify_error(
            {
                "type": "VERIFY_ERROR",
                "count": 1,
                "quest": "FIND_GREEN",
                "code": "INVALID_FRAME",
            }
        ) == ("INVALID_FRAME", 1)
        with pytest.raises(protocol.ProtocolError):
            protocol.validate_verify_error(
                {
                    "type": "VERIFY_ERROR",
                    "count": 1,
                    "quest": "FIND_GREEN",
                    "code": "NO_GREEN",
                }
            )

    def test_perf_metric_is_separate_and_bounded(self):
        assert protocol.validate_perf_metric(
            {
                "type": "PERF_METRIC",
                "count": 1,
                "capture_us": 1200,
                "verifier_us": 300,
            }
        ) == (1200, 300, 1)
        with pytest.raises(protocol.ProtocolError):
            protocol.validate_perf_metric(
                {
                    "type": "PERF_METRIC",
                    "count": 1,
                    "capture_us": 1200,
                    "verifier_us": 300,
                    "green_ratio_bp": 1,
                }
            )
