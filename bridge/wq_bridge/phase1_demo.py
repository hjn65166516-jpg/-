"""TASK-007 Phase 1 happy-path demo driver.

Usage:
    python -m bridge.wq_bridge.phase1_demo --port COM15 [--request-id demo-0001]

Sends exactly one START_FIND_GREEN and verifies the deterministic
ACK -> QUEST_STARTED pair. Exits non-zero on any deviation (fail closed).
"""

from __future__ import annotations

import argparse
import sys
import uuid

from . import protocol
from .serial_link import SerialJsonlLink


def run_phase1(port: str, request_id: str, timeout: float) -> int:
    with SerialJsonlLink(port, timeout=timeout) as link:
        line = protocol.encode_start_find_green(request_id)
        # Bounded deterministic retry: bytes sent right after a device reset
        # can be dropped during USB enumeration; replays are idempotent.
        ack = None
        for attempt in range(1, 11):
            print(f"[bridge] TX {line} (attempt {attempt})")
            link.send_command_line("")
            link.send_command_line(line)
            try:
                message = link.read_message(timeout)
            except protocol.ProtocolError:
                continue
            if message.get("type") == protocol.RESPONSE_READY:
                print(f"[bridge] RX {message}")
                try:
                    message = link.read_message(timeout)
                except protocol.ProtocolError:
                    continue
            print(f"[bridge] RX {message}")
            if message.get("type") == protocol.RESPONSE_ACK:
                ack = message
                break
            if message.get("type") == protocol.RESPONSE_ERROR:
                if message.get("request_id") is None:
                    continue  # boot-garbage rejection: retry
                raise protocol.ProtocolError(
                    protocol.ERROR_STATE_BUSY, f"device rejected command: {message}"
                )
        if ack is None:
            raise protocol.ProtocolError(
                protocol.ERROR_MALFORMED_JSON, "no ACK after 10 retries"
            )
        protocol.validate_ack(ack, request_id)

        started = link.read_message(timeout)
        print(f"[bridge] RX {started}")
        start_count = protocol.validate_quest_started(started, request_id)

        print(
            f"[bridge] PHASE1_OK request_id={request_id} start_count={start_count}"
        )
        return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="TASK-007 Phase 1 demo driver")
    parser.add_argument("--port", required=True, help="serial port, e.g. COM15")
    parser.add_argument(
        "--request-id",
        default=None,
        help="bounded request id (default: random hex)",
    )
    parser.add_argument("--timeout", type=float, default=2.0)
    args = parser.parse_args(argv)

    request_id = args.request_id or uuid.uuid4().hex[:16]
    try:
        protocol.validate_request_id(request_id)
    except protocol.ProtocolError as exc:
        print(f"[bridge] invalid request id: {exc}", file=sys.stderr)
        return 2

    try:
        return run_phase1(args.port, request_id, args.timeout)
    except protocol.ProtocolError as exc:
        print(f"[bridge] PHASE1_FAIL {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
