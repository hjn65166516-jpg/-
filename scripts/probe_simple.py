#!/usr/bin/env python3
"""Simple probe reader for v4 continuous firmware."""
import serial
import time

ser = serial.Serial("COM15", 115200, timeout=1.0)
time.sleep(4.0)  # USB Serial/JTAG settle

# Drain
while ser.in_waiting:
    ser.read(ser.in_waiting)

buf = b""
deadline = time.time() + 15.0
while time.time() < deadline:
    if ser.in_waiting:
        buf += ser.read(ser.in_waiting)
    else:
        time.sleep(0.1)

ser.close()

txt = buf.decode("ascii", errors="replace")
if txt.strip():
    lines = [l for l in txt.strip().split("\n") if l.strip()]
    for l in lines:
        print(l)
    print(f"\n--- {len(lines)} lines ---")
    lv1 = txt.count('"lv":1')
    lv0 = txt.count('"lv":0')
    print(f"HIGH(1)={lv1}  LOW(0)={lv0}")
else:
    print("EMPTY - no data received")
