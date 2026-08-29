"""TASK-007 Phase 1 JSONL Demo protocol (wq-demo-jsonl/1).

DEV/DEMO contract mirror of firmware/task007_fast_demo. Every validation
rule here is deterministic and fail-closed; the same closed allowlist is
enforced independently on the ESP32. LLM/free-form text is never accepted
as a command input anywhere in this module.
"""

from __future__ import annotations

import json

PROTOCOL_VERSION = "wq-demo-jsonl/1"

MAX_LINE_BYTES = 256
REQUEST_ID_MIN_LEN = 1
REQUEST_ID_MAX_LEN = 64

COMMAND_START_FIND_GREEN = "START_FIND_GREEN"
COMMAND_GET_READY = "GET_READY"
ALLOWED_COMMAND_TYPES = frozenset(
    {COMMAND_GET_READY, COMMAND_START_FIND_GREEN}
)

RESPONSE_READY = "READY"
RESPONSE_ACK = "ACK"
RESPONSE_QUEST_STARTED = "QUEST_STARTED"
RESPONSE_ERROR = "ERROR"
RESPONSE_VERIFY_RESULT = "VERIFY_RESULT"
RESPONSE_VERIFY_ERROR = "VERIFY_ERROR"
RESPONSE_PERF_METRIC = "PERF_METRIC"
RESPONSE_CAMERA_COLOR_DIAG = "CAMERA_COLOR_DIAG"

ERROR_MALFORMED_JSON = "MALFORMED_JSON"
ERROR_UNKNOWN_TYPE = "UNKNOWN_TYPE"
ERROR_OVERSIZE = "OVERSIZE"
ERROR_BAD_REQUEST_ID = "BAD_REQUEST_ID"
ERROR_STATE_BUSY = "STATE_BUSY"
ERROR_CODES = frozenset(
    {
        ERROR_MALFORMED_JSON,
        ERROR_UNKNOWN_TYPE,
        ERROR_OVERSIZE,
        ERROR_BAD_REQUEST_ID,
        ERROR_STATE_BUSY,
    }
)

QUEST_FIND_GREEN = "FIND_GREEN"
VERIFY_RESULTS = frozenset({"SUCCESS", "FAIL", "UNCERTAIN"})
VERIFY_ERROR_CODES = frozenset({"INVALID_FRAME"})
COLOR_DIAG_ORDERS = frozenset({"A_BE", "B_LE"})
UINT32_MAX = 0xFFFFFFFF


class ProtocolError(Exception):
    """Fail-closed protocol rejection. `code` mirrors the firmware codes."""

    def __init__(self, code: str, detail: str) -> None:
        super().__init__(f"{code}: {detail}")
        self.code = code
        self.detail = detail


def validate_request_id(value: object) -> str:
    if not isinstance(value, str):
        raise ProtocolError(ERROR_BAD_REQUEST_ID, "request_id is not a string")
    if not (REQUEST_ID_MIN_LEN <= len(value) <= REQUEST_ID_MAX_LEN):
        raise ProtocolError(
            ERROR_BAD_REQUEST_ID,
            f"request_id length {len(value)} outside "
            f"{REQUEST_ID_MIN_LEN}..{REQUEST_ID_MAX_LEN}",
        )
    for ch in value:
        code = ord(ch)
        # Printable ASCII without space, '"' and '\' — mirrors firmware.
        if code < 0x21 or code > 0x7E or ch in ('"', "\\"):
            raise ProtocolError(
                ERROR_BAD_REQUEST_ID, f"request_id contains forbidden character"
            )
    return value


def encode_start_find_green(request_id: str) -> str:
    """Encode START_FIND_GREEN as one JSONL line (no newline)."""
    validate_request_id(request_id)
    return json.dumps(
        {"type": COMMAND_START_FIND_GREEN, "request_id": request_id},
        separators=(",", ":"),
        ensure_ascii=True,
    )


def encode_get_ready() -> str:
    """Encode the side-effect-free readiness handshake command."""
    return json.dumps(
        {"type": COMMAND_GET_READY}, separators=(",", ":"), ensure_ascii=True
    )


def parse_command(line: str) -> dict:
    """Strictly validate one PC->ESP32 command line (closed schema).

    Mirrors the firmware parser: exact member set, string types, closed
    type allowlist, bounded request_id. Raises ProtocolError otherwise.
    """
    if len(line.encode("utf-8")) > MAX_LINE_BYTES:
        raise ProtocolError(ERROR_OVERSIZE, "command line exceeds limit")
    try:
        document = json.loads(line)
    except json.JSONDecodeError as exc:
        raise ProtocolError(ERROR_MALFORMED_JSON, str(exc)) from exc
    if not isinstance(document, dict):
        raise ProtocolError(ERROR_MALFORMED_JSON, "command is not an object")
    keys = set(document.keys())
    if keys == {"type"}:
        command_type = document["type"]
        if not isinstance(command_type, str):
            raise ProtocolError(ERROR_MALFORMED_JSON, "type is not a string")
        if command_type == COMMAND_GET_READY:
            return {"type": COMMAND_GET_READY}
        raise ProtocolError(
            ERROR_MALFORMED_JSON,
            "START_FIND_GREEN requires exactly type/request_id",
        )
    if keys != {"type", "request_id"}:
        raise ProtocolError(
            ERROR_MALFORMED_JSON, "command does not match a closed schema"
        )
    command_type = document["type"]
    if not isinstance(command_type, str):
        raise ProtocolError(ERROR_MALFORMED_JSON, "type is not a string")
    if command_type == COMMAND_GET_READY:
        raise ProtocolError(
            ERROR_MALFORMED_JSON, "GET_READY must contain exactly type"
        )
    if command_type not in ALLOWED_COMMAND_TYPES:
        raise ProtocolError(ERROR_UNKNOWN_TYPE, f"unknown type {command_type!r}")
    request_id = validate_request_id(document["request_id"])
    return {"type": command_type, "request_id": request_id}


def parse_device_line(line: str) -> dict:
    """Parse one ESP32->PC JSONL line, skipping nothing.

    Non-JSON lines (e.g. ROM bootloader output at reset) are reported by
    callers via ProtocolError and must be tolerated only before READY.
    """
    try:
        document = json.loads(line)
    except json.JSONDecodeError as exc:
        raise ProtocolError(ERROR_MALFORMED_JSON, str(exc)) from exc
    if not isinstance(document, dict) or not isinstance(
        document.get("type"), str
    ):
        raise ProtocolError(ERROR_MALFORMED_JSON, "device line is not a message")
    return document


def validate_ack(message: dict, expected_request_id: str) -> None:
    if message.get("type") != RESPONSE_ACK:
        raise ProtocolError(ERROR_MALFORMED_JSON, "expected ACK")
    if message.get("request_id") != expected_request_id:
        raise ProtocolError(ERROR_MALFORMED_JSON, "ACK request_id mismatch")
    if message.get("status") != "accepted":
        raise ProtocolError(ERROR_MALFORMED_JSON, "ACK status mismatch")


def validate_quest_started(message: dict, expected_request_id: str) -> int:
    """Validate QUEST_STARTED and return the deterministic start_count."""
    if message.get("type") != RESPONSE_QUEST_STARTED:
        raise ProtocolError(ERROR_MALFORMED_JSON, "expected QUEST_STARTED")
    if message.get("request_id") != expected_request_id:
        raise ProtocolError(ERROR_MALFORMED_JSON, "QUEST_STARTED request_id mismatch")
    if message.get("quest") != QUEST_FIND_GREEN:
        raise ProtocolError(ERROR_MALFORMED_JSON, "QUEST_STARTED quest mismatch")
    start_count = message.get("start_count")
    if not isinstance(start_count, int) or isinstance(start_count, bool) or start_count < 1:
        raise ProtocolError(ERROR_MALFORMED_JSON, "QUEST_STARTED start_count invalid")
    return start_count


def validate_error(message: dict) -> str:
    if message.get("type") != RESPONSE_ERROR:
        raise ProtocolError(ERROR_MALFORMED_JSON, "expected ERROR")
    code = message.get("code")
    if not isinstance(code, str) or code not in ERROR_CODES:
        raise ProtocolError(ERROR_MALFORMED_JSON, "ERROR code invalid")
    request_id = message.get("request_id")
    if request_id is not None and not isinstance(request_id, str):
        raise ProtocolError(ERROR_MALFORMED_JSON, "ERROR request_id invalid")
    return code


def _validate_uint32(value: object, field: str, minimum: int = 0) -> int:
    if (
        not isinstance(value, int)
        or isinstance(value, bool)
        or value < minimum
        or value > UINT32_MAX
    ):
        raise ProtocolError(ERROR_MALFORMED_JSON, f"{field} invalid")
    return value


def validate_verify_result(message: dict) -> tuple[str, int, int]:
    """Validate the exact bounded Phase 2B diagnostic result shape."""
    if set(message) != {
        "type",
        "count",
        "quest",
        "result",
        "green_ratio_bp",
    }:
        raise ProtocolError(ERROR_MALFORMED_JSON, "VERIFY_RESULT shape invalid")
    if message.get("type") != RESPONSE_VERIFY_RESULT:
        raise ProtocolError(ERROR_MALFORMED_JSON, "expected VERIFY_RESULT")
    count = _validate_uint32(message.get("count"), "count", minimum=1)
    if message.get("quest") != QUEST_FIND_GREEN:
        raise ProtocolError(ERROR_MALFORMED_JSON, "VERIFY_RESULT quest invalid")
    result = message.get("result")
    if not isinstance(result, str) or result not in VERIFY_RESULTS:
        raise ProtocolError(ERROR_MALFORMED_JSON, "VERIFY_RESULT result invalid")
    ratio = message.get("green_ratio_bp")
    if (
        not isinstance(ratio, int)
        or isinstance(ratio, bool)
        or ratio < 0
        or ratio > 10000
    ):
        raise ProtocolError(
            ERROR_MALFORMED_JSON, "VERIFY_RESULT green_ratio_bp invalid"
        )
    expected_result = (
        "SUCCESS" if ratio >= 2500 else "FAIL" if ratio <= 800 else "UNCERTAIN"
    )
    if result != expected_result:
        raise ProtocolError(
            ERROR_MALFORMED_JSON,
            "VERIFY_RESULT result/green_ratio_bp mismatch",
        )
    return result, ratio, count


def validate_verify_error(message: dict) -> tuple[str, int]:
    """Validate a verifier execution failure, never a semantic FAIL."""
    if set(message) != {"type", "count", "quest", "code"}:
        raise ProtocolError(ERROR_MALFORMED_JSON, "VERIFY_ERROR shape invalid")
    if message.get("type") != RESPONSE_VERIFY_ERROR:
        raise ProtocolError(ERROR_MALFORMED_JSON, "expected VERIFY_ERROR")
    count = _validate_uint32(message.get("count"), "count", minimum=1)
    if message.get("quest") != QUEST_FIND_GREEN:
        raise ProtocolError(ERROR_MALFORMED_JSON, "VERIFY_ERROR quest invalid")
    code = message.get("code")
    if not isinstance(code, str) or code not in VERIFY_ERROR_CODES:
        raise ProtocolError(ERROR_MALFORMED_JSON, "VERIFY_ERROR code invalid")
    return code, count


def validate_perf_metric(message: dict) -> tuple[int, int, int]:
    """Validate separate engineering timing; it is not verification data."""
    if set(message) != {"type", "count", "capture_us", "verifier_us"}:
        raise ProtocolError(ERROR_MALFORMED_JSON, "PERF_METRIC shape invalid")
    if message.get("type") != RESPONSE_PERF_METRIC:
        raise ProtocolError(ERROR_MALFORMED_JSON, "expected PERF_METRIC")
    count = _validate_uint32(message.get("count"), "count", minimum=1)
    capture_us = _validate_uint32(message.get("capture_us"), "capture_us")
    verifier_us = _validate_uint32(message.get("verifier_us"), "verifier_us")
    return capture_us, verifier_us, count


def validate_camera_color_diag(message: dict) -> dict:
    """Validate one bounded aggregate byte-order diagnostic record."""
    expected_fields = {
        "type",
        "count",
        "order",
        "sample_count",
        "avg_r",
        "avg_g",
        "avg_b",
        "max_r",
        "max_g",
        "max_b",
        "min_r",
        "min_g",
        "min_b",
        "pass_count",
        "reject_g_low",
        "reject_gr_delta",
        "reject_gb_delta",
        "reject_spread",
        "reject_gr_ratio",
        "reject_gb_ratio",
    }
    if set(message) != expected_fields:
        raise ProtocolError(ERROR_MALFORMED_JSON, "CAMERA_COLOR_DIAG shape invalid")
    if message.get("type") != RESPONSE_CAMERA_COLOR_DIAG:
        raise ProtocolError(ERROR_MALFORMED_JSON, "expected CAMERA_COLOR_DIAG")
    _validate_uint32(message.get("count"), "count", minimum=1)
    if message.get("order") not in COLOR_DIAG_ORDERS:
        raise ProtocolError(ERROR_MALFORMED_JSON, "diagnostic order invalid")
    if message.get("sample_count") != 3600:
        raise ProtocolError(ERROR_MALFORMED_JSON, "sample_count invalid")
    for channel in ("r", "g", "b"):
        minimum = _validate_uint32(message.get(f"min_{channel}"), f"min_{channel}")
        average = _validate_uint32(message.get(f"avg_{channel}"), f"avg_{channel}")
        maximum = _validate_uint32(message.get(f"max_{channel}"), f"max_{channel}")
        if maximum > 255 or not minimum <= average <= maximum:
            raise ProtocolError(
                ERROR_MALFORMED_JSON, f"{channel} aggregate invalid"
            )
    for field in (
        "pass_count",
        "reject_g_low",
        "reject_gr_delta",
        "reject_gb_delta",
        "reject_spread",
        "reject_gr_ratio",
        "reject_gb_ratio",
    ):
        if _validate_uint32(message.get(field), field) > 3600:
            raise ProtocolError(ERROR_MALFORMED_JSON, f"{field} invalid")
    return message
