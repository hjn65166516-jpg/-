#!/usr/bin/env python3
"""Minimal probe reader — writes output to file."""
import serial
import time
import sys

OUTFILE = "D:\\黑客松\\probe_output.txt"

ser = serial.Serial("COM15", 115200, timeout=1.0)

# Wait for USB Serial/JTAG to reconnect after flash
time.sleep(2.0)

# Drain
while ser.in_waiting:
    ser.read(ser.in_waiting)

results = []
deadline = time.time() + 15.0
while time.time() < deadline:
    data = ser.read(64)
    if data:
        text = data.decode("ascii", errors="replace")
        results.append(text)
    else:
        time.sleep(0.1)

with open(OUTFILE, "w", encoding="utf-8") as f:
    f.write("".join(results))

print(f"Read {len(results)} chunks, wrote to {OUTFILE}")
print(f"Content: {''.join(results)[:500]}")
ser.close()
