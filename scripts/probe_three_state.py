#!/usr/bin/env python3
"""Three-state GPIO1 probe: idle / press / hold / release.

Records raw GPIO1 level at three phases:
  Phase 1: 5s idle (no touch)
  Phase 2: 10s "press and hold" window
  Phase 3: 5s after release
"""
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

buf = b""
lines = []

def read_phase(duration_s, label):
    global buf, lines
    print(f"\n[{time.time():.1f}] --- PHASE: {label} ({duration_s}s) ---")
    deadline = time.time() + duration_s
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
                lines.append(text)

# Phase 1: Idle — DO NOT touch the button
read_phase(5.0, "IDLE — do not touch button")

# Phase 2: Press and hold
print(f"\n[{time.time():.1f}] >>> PRESS AND HOLD THE BUTTON NOW! <<<")
read_phase(10.0, "PRESS AND HOLD")

# Phase 3: Release
print(f"\n[{time.time():.1f}] >>> RELEASE THE BUTTON NOW (if not already) <<<")
read_phase(5.0, "AFTER RELEASE")

# Analysis
print(f"\n{'='*60}")
print(f"=== ANALYSIS ({len(lines)} readings) ===")

levels_idle = []
levels_press = []
levels_release = []

# Split by timestamp phases (approximate based on order)
total = len(lines)
p1_end = total * 5 // 20  # 5/20
p2_end = total * 15 // 20 # 15/20

for i, line in enumerate(lines):
    if '"level":0' in line:
        lvl = 0
    elif '"level":1' in line:
        lvl = 1
    else:
        continue
    if i < p1_end:
        levels_idle.append(lvl)
    elif i < p2_end:
        levels_press.append(lvl)
    else:
        levels_release.append(lvl)

def summarize(name, levels):
    if not levels:
        print(f"  {name}: no data")
        return None
    high = sum(1 for l in levels if l == 1)
    low = sum(1 for l in levels if l == 0)
    dominant = "HIGH" if high > low else "LOW"
    print(f"  {name}: {len(levels)} readings, HIGH={high}, LOW={low}, dominant={dominant}")
    return dominant

idle_dom = summarize("IDLE", levels_idle)
press_dom = summarize("PRESS+HOLD", levels_press)
release_dom = summarize("RELEASE", levels_release)

print(f"\n=== SEQUENCE ===")
print(f"  idle:   {idle_dom}")
print(f"  press:  {press_dom}")
print(f"  release:{release_dom}")

if idle_dom == "LOW" and press_dom == "HIGH" and release_dom == "LOW":
    print(f"\n  CONFIRMED: LOW -> HIGH -> LOW")
    print(f"  Button is ACTIVE-HIGH (idle=LOW, pressed=HIGH)")
elif idle_dom == "HIGH" and press_dom == "LOW" and release_dom == "HIGH":
    print(f"\n  CONFIRMED: HIGH -> LOW -> HIGH")
    print(f"  Button is ACTIVE-LOW (idle=HIGH, pressed=LOW) — standard")
else:
    print(f"\n  UNEXPECTED sequence — investigate hardware")

ser.close()
