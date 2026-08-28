"""TASK-007 Phase 1 acceptance script (AC-P1-01 .. AC-P1-09).

Usage:
    python -m bridge.wq_bridge.phase1_acceptance --port COM15 [--duration 120]

The device FSM allows one quest per power session, so the script runs in a
fixed order against a freshly reset board:

  1. happy path            AC-P1-01..04
  2. negative rejections   AC-P1-05, AC-P1-06, oversize/bad-id/free-text
  3. duplicate + busy      AC-P1-07
  4. stability loop        AC-P1-09 (duplicate replays + negative noise)

AC-P1-08 is a design property (closed allowlist, no free-form command
field); the free-text case below is its wire-level evidence.
"""

from __future__ import annotations

import argparse
import sys
import time

from . import protocol
from .serial_link import SerialJsonlLink

RESULTS: list[tuple[str, bool, str]] = []


def record(ac: str, passed: bool, detail: str) -> None:
    RESULTS.append((ac, passed, detail))
    marker = "PASS" if passed else "FAIL"
    print(f"[{marker}] {ac}: {detail}")


def expect_error(link: SerialJsonlLink, timeout: float, code: str) -> bool:
    message = link.read_message(timeout)
    return message.get("type") == "ERROR" and message.get("code") == code


def run(port: str, timeout: float, duration: float) -> int:
    request_id = "t007-p1-acc"

    with SerialJsonlLink(port, timeout=timeout) as link:
        stale = link.drain_queued()
        if stale:
            print(f"[bridge] drained {stale} queued line(s) before sync")
        # ---- 1. Happy path: AC-P1-01..04 -------------------------------
        # Bounded deterministic retry: the first bytes after a device reset
        # can be dropped during USB enumeration. Replays are idempotent on
        # the device (identical ACK + QUEST_STARTED, start_count unchanged).
        ack = None
        for attempt in range(1, 11):
            # Padding newline: closes any unterminated garbage tail still
            # draining on the device so the real command stays intact.
            link.send_command_line("")
            link.send_command_line(protocol.encode_start_find_green(request_id))
            try:
                message = link.read_message(timeout)
            except protocol.ProtocolError:
                continue
            if message.get("type") == protocol.RESPONSE_READY:
                try:
                    message = link.read_message(timeout)
                except protocol.ProtocolError:
                    continue
            if message.get("type") == protocol.RESPONSE_ACK:
                ack = message
                break
            if message.get("type") == protocol.RESPONSE_ERROR:
                if message.get("request_id") is None:
                    # Device-level rejection of boot-time garbage (e.g. ROM
                    # bootloader residue after an esptool reset): noise, retry.
                    print(f"[bridge] sync noise: {message}")
                    continue
                record("SYNC", False,
                       f"device not freshly reset (attempt {attempt}): {message}")
                return summarize()
        if ack is None:
            record("SYNC", False, "no ACK after 10 deterministic retries")
            return summarize()

        ok_ack = (
            ack.get("type") == "ACK"
            and ack.get("request_id") == request_id
            and ack.get("status") == "accepted"
        )
        record("AC-P1-02/03", ok_ack, f"ACK exact match: {ack}")

        started = link.read_message(timeout)
        try:
            start_count = protocol.validate_quest_started(started, request_id)
            record("AC-P1-01/04", True, f"QUEST_STARTED FIND_GREEN: {started}")
        except protocol.ProtocolError as exc:
            record("AC-P1-01/04", False, f"QUEST_STARTED invalid: {exc}")
            return summarize()

        # ---- 2. Negatives: AC-P1-05, AC-P1-06, bounds ------------------
        link.send_command_line("{this is not json")
        record("AC-P1-05", expect_error(link, timeout, "MALFORMED_JSON"),
               "malformed JSON rejected, no execution")

        link.send_command_line('{"type":"OPEN_DOOR","request_id":"evil-1"}')
        record("AC-P1-06", expect_error(link, timeout, "UNKNOWN_TYPE"),
               "unknown command type rejected, no execution")

        # 295 bytes total: over the device's 256-byte bound, under the
        # harness cap (MAX_LINE_BYTES + 64) so the link will transmit it.
        link.send_command_line('{"type":"START_FIND_GREEN","request_id":"'
                               + "x" * 250 + '"}')
        record("BOUND-OVERSIZE", expect_error(link, timeout, "OVERSIZE"),
               "oversized line rejected")

        link.send_command_line('{"type":"START_FIND_GREEN","request_id":""}')
        record("BOUND-BAD-ID", expect_error(link, timeout, "BAD_REQUEST_ID"),
               "empty request_id rejected")

        link.send_command_line('{"type":"START_FIND_GREEN","request_id":"ok",'
                               '"extra":"field"}')
        record("BOUND-CLOSED-SCHEMA",
               expect_error(link, timeout, "MALFORMED_JSON"),
               "unknown member rejected")

        link.send_command_line("find a green thing and show it on the screen")
        record("AC-P1-08", expect_error(link, timeout, "MALFORMED_JSON"),
               "free-form text is not a command")

        link.send_command_line('{"type":"START_FIND_GREEN","request_id":"other-id"}')
        record("STATE-BUSY", expect_error(link, timeout, "STATE_BUSY"),
               "different request_id while active rejected")

        # ---- 3. Duplicate idempotency: AC-P1-07 ------------------------
        link.send_command_line(protocol.encode_start_find_green(request_id))
        replay_ack = link.read_message(timeout)
        replay_started = link.read_message(timeout)
        try:
            protocol.validate_ack(replay_ack, request_id)
            replay_count = protocol.validate_quest_started(replay_started, request_id)
            record("AC-P1-07", replay_count == start_count,
                   f"replay kept start_count={replay_count} (no second execution)")
        except protocol.ProtocolError as exc:
            record("AC-P1-07", False, f"replay response invalid: {exc}")

        # ---- 4. Stability: AC-P1-09 -------------------------------------
        deadline = time.monotonic() + duration
        replays = 0
        noise = 0
        failures = 0
        worst_latency = 0.0
        while time.monotonic() < deadline:
            t0 = time.monotonic()
            link.send_command_line(protocol.encode_start_find_green(request_id))
            ack = link.read_message(timeout)
            started = link.read_message(timeout)
            worst_latency = max(worst_latency, time.monotonic() - t0)
            if (
                ack.get("type") != "ACK"
                or ack.get("request_id") != request_id
            ):
                failures += 1
                continue
            try:
                if protocol.validate_quest_started(started, request_id) != start_count:
                    failures += 1
                    continue
            except protocol.ProtocolError:
                failures += 1
                continue
            replays += 1

            if replays % 10 == 0:
                link.send_command_line("{noise")
                if not expect_error(link, timeout, "MALFORMED_JSON"):
                    failures += 1
                else:
                    noise += 1

        record(
            "AC-P1-09",
            failures == 0 and replays > 0,
            f"{duration:.0f}s loop: {replays} idempotent replays, {noise} noise "
            f"rejections, {failures} failures, worst latency "
            f"{worst_latency * 1000:.0f} ms",
        )

    return summarize()


def summarize() -> int:
    failed = [r for r in RESULTS if not r[1]]
    print(f"\nSUMMARY: {len(RESULTS) - len(failed)}/{len(RESULTS)} checks passed")
    return 1 if failed else 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="TASK-007 Phase 1 acceptance")
    parser.add_argument("--port", required=True)
    parser.add_argument("--timeout", type=float, default=2.0)
    parser.add_argument("--duration", type=float, default=120.0,
                        help="stability loop duration in seconds (AC-P1-09)")
    args = parser.parse_args(argv)
    try:
        return run(args.port, args.timeout, args.duration)
    except protocol.ProtocolError as exc:
        print(f"[bridge] abort: {exc}", file=sys.stderr)
        return summarize() or 1


if __name__ == "__main__":
    raise SystemExit(main())
