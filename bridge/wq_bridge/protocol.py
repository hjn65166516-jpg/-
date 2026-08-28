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
ALLOWED_COMMAND_TYPES = frozenset({COMMAND_START_FIND_GREEN})

RESPONSE_READY = "READY"
RESPONSE_ACK = "ACK"
RESPONSE_QUEST_STARTED = "QUEST_STARTED"
RESPONSE_ERROR = "ERROR"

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
    """Encode the single allowed command as one JSONL line (no newline)."""
    validate_request_id(request_id)
    return json.dumps(
        {"type": COMMAND_START_FIND_GREEN, "request_id": request_id},
        separators=(",", ":"),
        ensure_ascii=True,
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
    if set(document.keys()) != {"type", "request_id"}:
        raise ProtocolError(
            ERROR_MALFORMED_JSON, "command must contain exactly type/request_id"
        )
    command_type = document["type"]
    if not isinstance(command_type, str):
        raise ProtocolError(ERROR_MALFORMED_JSON, "type is not a string")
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
