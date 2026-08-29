#!/usr/bin/env python3
"""Read GPIO1 probe output for 30 seconds."""
import serial
import time
import sys

PORT = "COM15"
BAUD = 115200

ser = serial.Serial(PORT, BAUD, timeout=1.0)
time.sleep(3.0)

# Drain
while ser.in_waiting:
    ser.read(ser.in_waiting)

print(f"[{time.time():.1f}] === GPIO1 PROBE LISTENING (30s) ===")
print(f"Press the GPIO1 button NOW, 2-3 times.\n")

deadline = time.time() + 30.0
buf = b""
events = []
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
            print(f"[{time.time():.1f}] {text}")
            events.append(text)

print(f"\n=== SUMMARY ({len(events)} lines) ===")
level0 = sum(1 for e in events if '"level":0' in e)
level1 = sum(1 for e in events if '"level":1' in e)
print(f"  Level HIGH (1): {level1} readings")
print(f"  Level LOW  (0): {level0} readings")
if level0 > 0:
    print(f"\n  RESULT: GPIO1 DOES go LOW on button press. Hardware OK.")
elif level1 > 0:
    print(f"\n  RESULT: GPIO1 stays HIGH. Button press NOT detected.")
    print(f"  This is a HARDWARE issue (wire/button/pin), not firmware.")
else:
    print(f"\n  RESULT: No data received. Serial issue.")

ser.close()
