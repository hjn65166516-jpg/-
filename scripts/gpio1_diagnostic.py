#!/usr/bin/env python3
"""GPIO1 event-chain diagnostic for TASK-007 Camera P0.

Sends GET_READY + START_FIND_GREEN, then listens for 60 seconds
logging every device event with timestamps. Use this to determine
where the event chain stops when GPIO1 is pressed.
"""
import json
import serial
import sys
import time
import uuid

PORT = "COM15"
BAUD = 115200


def main():
    print(f"[{time.time():.1f}] Opening {PORT} @ {BAUD}...")
    ser = serial.Serial(PORT, BAUD, timeout=1.0)
    time.sleep(3.0)  # USB Serial/JTAG settle

    # Drain any residual output (ROM bootloader lines, etc.)
    drained = 0
    while ser.in_waiting:
        data = ser.read(ser.in_waiting)
        drained += len(data)
        text = data.decode("ascii", errors="replace").strip()
        if text:
            print(f"[{time.time():.1f}] DRAIN: {text}")
    if drained:
        print(f"[{time.time():.1f}] Drained {drained} bytes of residual output")

    # Step 1: GET_READY
    cmd = json.dumps({"type": "GET_READY"}, separators=(",", ":")) + "\n"
    ser.write(cmd.encode("ascii"))
    ser.flush()
    print(f"[{time.time():.1f}] >>> {cmd.strip()}")

    responses = []
    deadline = time.time() + 5.0
    buf = b""
    while time.time() < deadline:
        if ser.in_waiting:
            buf += ser.read(ser.in_waiting)
        else:
            time.sleep(0.05)
            continue
        while b"\n" in buf:
            line, buf = buf.split(b"\n", 1)
            text = line.decode("ascii", errors="replace").strip()
            if text:
                print(f"[{time.time():.1f}] <<< {text}")
                responses.append(text)

    ready = [r for r in responses if '"READY"' in r]
    if not ready:
        print(f"\n*** FATAL: No READY response. Device may have issues. ***")
        print(f"*** Raw responses: {responses} ***")
        ser.close()
        sys.exit(1)

    ready_obj = json.loads(ready[0])
    print(f"\n[{time.time():.1f}] === DEVICE STATUS ===")
    print(f"  fw:      {ready_obj.get('fw')}")
    print(f"  schema:  {ready_obj.get('schema')}")
    print(f"  lcd:     {ready_obj.get('lcd')}")
    print(f"  button:  {ready_obj.get('button')}")
    print(f"  camera:  {ready_obj.get('camera')}")

    # Step 2: START_FIND_GREEN
    req_id = "diag-" + uuid.uuid4().hex[:8]
    cmd = json.dumps(
        {"type": "START_FIND_GREEN", "request_id": req_id},
        separators=(",", ":")) + "\n"
    ser.write(cmd.encode("ascii"))
    ser.flush()
    print(f"\n[{time.time():.1f}] >>> {cmd.strip()}")

    responses = []
    deadline = time.time() + 5.0
    buf = b""
    while time.time() < deadline:
        if ser.in_waiting:
            buf += ser.read(ser.in_waiting)
        else:
            time.sleep(0.05)
            continue
        while b"\n" in buf:
            line, buf = buf.split(b"\n", 1)
            text = line.decode("ascii", errors="replace").strip()
            if text:
                print(f"[{time.time():.1f}] <<< {text}")
                responses.append(text)

    ack = any('"ACK"' in r for r in responses)
    quest = any('"QUEST_STARTED"' in r for r in responses)
    busy = any('"STATE_BUSY"' in r for r in responses)

    if busy:
        print(f"\n[{time.time():.1f}] STATE_BUSY — quest already active from previous session")
    elif ack and quest:
        print(f"\n[{time.time():.1f}] START_FIND_GREEN: ACCEPTED")
    elif not ack:
        print(f"\n*** FATAL: No ACK for START_FIND_GREEN ***")
        print(f"*** Responses: {responses} ***")
        ser.close()
        sys.exit(1)

    print(f"\n[{time.time():.1f}] === LISTENING FOR GPIO1 EVENTS (60 seconds) ===")
    print(f"  Owner: Please press GPIO1 button NOW.")
    print(f"  Expected chain: BUTTON_PRESSED -> CAPTURE_START -> CAPTURE_OK -> VERIFY_RESULT")
    print()

    deadline = time.time() + 60.0
    buf = b""
    event_count = 0
    event_types = []
    while time.time() < deadline:
        if ser.in_waiting:
            buf += ser.read(ser.in_waiting)
        else:
            time.sleep(0.05)
            continue
        while b"\n" in buf:
            line, buf = buf.split(b"\n", 1)
            text = line.decode("ascii", errors="replace").strip()
            if text:
                event_count += 1
                ts = time.time()
                print(f"[{ts:.1f}] EVT {event_count}: {text}")
                event_types.append(text)
                # Check for reset indicators
                if "READY" in text and event_count > 2:
                    print(f"[{ts:.1f}] !!! DEVICE RESET DETECTED — READY appeared mid-session")

    print(f"\n[{time.time():.1f}] === DIAGNOSTIC SUMMARY ===")
    print(f"  Total events received: {event_count}")
    button_count = sum(1 for e in event_types if '"BUTTON_PRESSED"' in e)
    capture_start = sum(1 for e in event_types if '"CAPTURE_START"' in e)
    capture_ok = sum(1 for e in event_types if '"CAPTURE_OK"' in e)
    capture_err = sum(1 for e in event_types if '"CAPTURE_ERROR"' in e)
    verify = sum(1 for e in event_types if '"VERIFY_RESULT"' in e)
    verify_err = sum(1 for e in event_types if '"VERIFY_ERROR"' in e)
    perf = sum(1 for e in event_types if '"PERF_METRIC"' in e)
    diag = sum(1 for e in event_types if '"CAMERA_COLOR_DIAG"' in e)
    ready_mid = sum(1 for e in event_types if '"READY"' in e)

    print(f"  BUTTON_PRESSED:     {button_count}")
    print(f"  CAPTURE_START:      {capture_start}")
    print(f"  CAPTURE_OK:         {capture_ok}")
    print(f"  CAPTURE_ERROR:      {capture_err}")
    print(f"  VERIFY_RESULT:      {verify}")
    print(f"  VERIFY_ERROR:       {verify_err}")
    print(f"  PERF_METRIC:        {perf}")
    print(f"  CAMERA_COLOR_DIAG:  {diag}")
    print(f"  READY (reset?):     {ready_mid}")

    # Diagnosis
    print(f"\n  === DIAGNOSIS ===")
    if event_count == 0:
        print(f"  STOP: Zero events. Either button not pressed, GPIO1 not wired,")
        print(f"        or button polling path is broken. Check hardware wiring.")
    elif button_count == 0:
        print(f"  STOP: No BUTTON_PRESSED events. GPIO1/button polling regression.")
        print(f"        Do NOT continue Camera debugging.")
    elif button_count > 0 and capture_start == 0:
        print(f"  STOP: BUTTON_PRESSED received but no CAPTURE_START.")
        print(f"        Quest state may not be FIND_GREEN active.")
    elif capture_start > 0 and capture_ok == 0 and capture_err == 0:
        print(f"  STOP: CAPTURE_START but no terminal event.")
        print(f"        Camera capture hung — check esp_camera_fb_get.")
    elif capture_start > 0 and capture_err > 0 and capture_ok == 0:
        print(f"  STOP: Camera capture failed. Check CAPTURE_ERROR code.")
    elif capture_ok > 0 and verify == 0 and verify_err == 0:
        print(f"  STOP: CAPTURE_OK but no VERIFY_RESULT. Verifier crashed.")
    else:
        print(f"  OK: Full event chain present.")

    # Dump all event types for analysis
    print(f"\n  All events:")
    for i, e in enumerate(event_types):
        print(f"    [{i+1}] {e}")

    ser.close()


if __name__ == "__main__":
    main()
