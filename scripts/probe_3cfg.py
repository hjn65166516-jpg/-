#!/usr/bin/env python3
"""Read 3-config GPIO1 probe — listens 20 seconds.

During each config phase (3s each, repeats), press and hold the button
to see if the level changes under any pull configuration.
"""
import serial
import time

PORT = "COM15"
BAUD = 115200

ser = serial.Serial(PORT, BAUD, timeout=1.0)
time.sleep(3.0)
while ser.in_waiting:
    ser.read(ser.in_waiting)

print(f"[{time.time():.1f}] === 3-CONFIG GPIO1 PROBE (20s) ===")
print(f"Press and hold the button during each phase!")
print(f"  A_PULLUP:   internal pull-up")
print(f"  B_FLOATING: no pull (module drives S)")
print(f"  C_PULLDOWN: internal pull-down")
print()

buf = b""
lines = []
deadline = time.time() + 20.0
while time.time() < deadline:
    if ser.in_waiting:
        buf += ser.read(ser.in_waiting)
    else:
        time.sleep(0.02)
        continue
    while b"\n" in buf:
        line, buf = buf.split(b"\n", 1)
        text = line.decode("ascii", errors="replace").strip()
        if text:
            print(f"[{time.time():.1f}] {text}")
            lines.append(text)

print(f"\n{'='*60}")
print(f"=== SUMMARY ({len(lines)} lines) ===")
for cfg in ["A_PULLUP", "B_FLOATING", "C_PULLDOWN"]:
    cfg_lines = [l for l in lines if f'"{cfg}"' in l]
    highs = sum(1 for l in cfg_lines if '"level":1' in l)
    lows = sum(1 for l in cfg_lines if '"level":0' in l)
    changes = [l for l in cfg_lines if '"change":true' in l]
    print(f"  {cfg}: {len(cfg_lines)} readings, HIGH={highs}, LOW={lows}, transitions={len(changes)}")
    if changes:
        for c in changes:
            print(f"    TRANSITION: {c}")

# Overall verdict
any_change = any('"change":true' in l for l in lines)
any_high = any('"level":1' in l for l in lines)
print(f"\n  Any level transitions: {any_change}")
print(f"  Any HIGH readings:    {any_high}")
if not any_change:
    print(f"\n  GPIO1 NEVER CHANGES under any pull config.")
    print(f"  The pin is likely held hard to a fixed voltage externally.")
    print(f"  Check: is S wire actually connected to GPIO1?")

ser.close()
