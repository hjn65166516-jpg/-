#!/usr/bin/env python3
"""Minimal serial bridge for TASK-007 Camera P0 visual verification.

Usage:
    python scripts/serial_bridge.py              # interactive mode
    python scripts/serial_bridge.py --ready      # just GET_READY
    python scripts/serial_bridge.py --quest      # GET_READY + START_FIND_GREEN
"""
import argparse
import json
import serial
import sys
import time
import uuid

PORT = "COM15"
BAUD = 115200
TIMEOUT_S = 10.0


def open_port():
    ser = serial.Serial(PORT, BAUD, timeout=TIMEOUT_S)
    time.sleep(2.0)  # allow USB Serial/JTAG to settle after reset
    # drain any residual output
    while ser.in_waiting:
        ser.read(ser.in_waiting)
    return ser


def send_line(ser, obj):
    line = json.dumps(obj, separators=(",", ":")) + "\n"
    ser.write(line.encode("ascii"))
    ser.flush()
    print(f">>> {line.strip()}")


def read_responses(ser, wait_s=3.0, max_lines=20):
    deadline = time.time() + wait_s
    lines = []
    buf = b""
    while time.time() < deadline and len(lines) < max_lines:
        if ser.in_waiting:
            buf += ser.read(ser.in_waiting)
        elif buf:
            time.sleep(0.1)
            continue
        else:
            time.sleep(0.1)
            continue
        while b"\n" in buf:
            line, buf = buf.split(b"\n", 1)
            text = line.decode("ascii", errors="replace").strip()
            if text:
                print(f"<<< {text}")
                lines.append(text)
    return lines


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", default=PORT)
    parser.add_argument("--ready", action="store_true")
    parser.add_argument("--quest", action="store_true")
    args = parser.parse_args()

    print(f"Opening {args.port} @ {BAUD}...")
    ser = open_port()
    print("Connected. UART is live.\n")

    if args.ready or args.quest:
        # Step 1: GET_READY
        send_line(ser, {"type": "GET_READY"})
        responses = read_responses(ser, wait_s=5.0)

        ready_ok = any('"READY"' in r for r in responses)
        if not ready_ok:
            print("\n*** GET_READY failed — no READY response ***")
            sys.exit(1)
        print(f"\nGET_READY: PASS\n")

    if args.quest:
        # Step 2: START_FIND_GREEN
        req_id = "cam-p0-" + uuid.uuid4().hex[:8]
        send_line(ser, {"type": "START_FIND_GREEN", "request_id": req_id})
        responses = read_responses(ser, wait_s=5.0)

        ack_ok = any('"ACK"' in r for r in responses)
        quest_ok = any('"QUEST_STARTED"' in r for r in responses)
        if not (ack_ok and quest_ok):
            print("\n*** START_FIND_GREEN failed ***")
            sys.exit(1)
        print(f"\nSTART_FIND_GREEN: PASS")
        print(f"LCD should show: FIND GREEN")
        print(f"Camera preview active on next GPIO1 press.\n")

    if not args.ready and not args.quest:
        # Interactive mode
        print("Interactive mode. Type JSON commands, 'q' to quit.\n")
        while True:
            try:
                user_input = input(">>> ").strip()
            except (EOFError, KeyboardInterrupt):
                break
            if user_input.lower() in ("q", "quit", "exit"):
                break
            if not user_input:
                continue
            if not user_input.startswith("{"):
                user_input = '{"type":"' + user_input + '"}'
            ser.write((user_input + "\n").encode("ascii"))
            ser.flush()
            read_responses(ser, wait_s=3.0)

    # Keep listening for capture events
    print("\nListening for device events (BUTTON_PRESSED, CAPTURE_*, VERIFY_*)...")
    print("Press GPIO1 button on the board to trigger a capture.")
    print("Press Ctrl+C to stop.\n")
    try:
        while True:
            read_responses(ser, wait_s=1.0, max_lines=50)
    except KeyboardInterrupt:
        print("\nStopped.")

    ser.close()


if __name__ == "__main__":
    main()
