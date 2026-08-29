# TASK-007 Phase 2B — Local Deterministic FIND_GREEN Verifier

Status: DEV/DEMO only, under `DEC-015 — Fast Demo Architecture Waiver`.
Not a production `DeviceTransport`. Does not use ROROLEE, agent_link, BLE,
`screen0`, or Generic I/O `0x33` (AC-712).

## Purpose

Smallest deterministic command/event loop between the PC Bridge and the
ESP32-S3 over USB Serial / JSONL:

```text
PC Bridge -> {"type":"GET_READY"}
ESP32     -> {"type":"READY","fw":"task007-p2b",
              "schema":"wq-demo-jsonl/1","lcd":"ok",
              "button":"ok","camera":"ok"}
PC Bridge -> {"type":"START_FIND_GREEN","request_id":"<bounded>"}
ESP32     -> {"type":"ACK","request_id":"<same>","status":"accepted"}
ESP32     -> {"type":"QUEST_STARTED","request_id":"<same>",
              "quest":"FIND_GREEN","start_count":1}
```

Phase 2B preserves the accepted gated capture path and adds one local,
deterministic diagnostic verification result:

```text
ESP32 -> {"type":"BUTTON_PRESSED","button":"GPIO1","count":<n>}
ESP32 -> {"type":"CAPTURE_START","count":<n>}
ESP32 -> {"type":"CAPTURE_OK","count":<n>,"width":240,"height":240,
          "format":"RGB565","len":115200}
ESP32 -> {"type":"VERIFY_RESULT","count":<n>,"quest":"FIND_GREEN",
          "result":"SUCCESS|FAIL|UNCERTAIN","green_ratio_bp":<0..10000>}
```

`VERIFY_RESULT` is diagnostic only. TASK-004 authoritative success
integration, image persistence/upload, Cloud Vision, Agent Stack, ADD_TREE,
World Growth, and personality feedback are NOT part of Phase 2B. No raw
pixel data ever leaves the device.

## Protocol: `wq-demo-jsonl/1`

Newline-delimited JSON over the ESP32-S3 USB Serial/JTAG console (COM15 on
the accepted board). All limits are fail-closed.

### PC -> ESP32 (closed allowlist)

| Rule | Limit |
|---|---|
| Line length | <= 256 bytes excluding newline; longer lines are discarded and rejected `OVERSIZE` |
| Termination | A line that goes silent without a newline is rejected `OVERSIZE` (fail closed); only the remainder of that same line is discarded, the next line is never consumed |
| JSON | Strict parse; malformed -> `MALFORMED_JSON` |
| Schema | `GET_READY` is exactly `{"type":"GET_READY"}`; `START_FIND_GREEN` has exactly `type` and `request_id`; unknown/missing members rejected |
| `type` | Must be the string `GET_READY` or `START_FIND_GREEN`; anything else with the two-member command shape -> `UNKNOWN_TYPE` |
| `request_id` | 1..64 printable ASCII chars, no space / `"` / `\`; otherwise -> `BAD_REQUEST_ID` |
| State | New id while a quest is active -> `STATE_BUSY`; same id -> idempotent replay |

`GET_READY` only reports already-known subsystem readiness. It does not
change quest state or `start_count`, render the LCD, capture a frame, run the
verifier, reward, grow the world, or contact Agent Stack. Repeated requests
are safe and deterministic. Free-form LLM text can never become a command:
the allowlist has no free-form field that reaches hardware.

### ESP32 -> PC

| Message | When |
|---|---|
| `READY` (`fw`, `schema`, `lcd`, `button`, `camera`) | exactly once in response to each valid `GET_READY`; never emitted unsolicited at boot |
| `ACK` (`request_id`, `status:"accepted"`) | command accepted |
| `QUEST_STARTED` (`request_id`, `quest:"FIND_GREEN"`, `start_count`) | after ACK |
| `ERROR` (`request_id` or null, `code`) | every rejection |
| `BUTTON_PRESSED` (`button:"GPIO1"`, `count`) | one validated button press |
| `CAPTURE_START` (`count`) | accepted press while FIND_GREEN is active |
| `CAPTURE_OK` (`count`, `width`, `height`, `format`, `len`) | one frame captured |
| `CAPTURE_ERROR` (`count`, `code`) | capture failed closed (`CAMERA_UNAVAILABLE`, `FRAME_TIMEOUT`, `FRAME_EMPTY`) |
| `VERIFY_RESULT` (`count`, `quest:"FIND_GREEN"`, closed `result`, `green_ratio_bp`) | valid frame produced a deterministic diagnostic result |
| `VERIFY_ERROR` (`count`, `quest:"FIND_GREEN"`, `code:"INVALID_FRAME"`) | valid acquisition could not be verified; never converted to semantic `FAIL` |
| `CAMERA_COLOR_DIAG` (`count`, closed `order`, bounded channel/rejection aggregates) | diagnostic build only; two records per valid frame, one for `A_BE` and one for `B_LE` |
| `PERF_METRIC` (`count`, `capture_us`, `verifier_us`) | bounded engineering timing, separate from verification-domain fields |

`start_count` = quests actually started since boot. A duplicate `request_id`
replays the identical ACK + QUEST_STARTED pair without incrementing
`start_count` (AC-P1-07 evidence). One quest per power session; power cycle
resets the FSM.

ESP_LOG is disabled so the console stream is pure JSONL; ROM bootloader
output at reset is the only non-JSONL output and must be skipped by readers.
The application emits no unsolicited boot READY. After initialization it
waits for a strict `GET_READY`, then writes one bounded READY record with one
terminating newline. All application protocol events use one allocation-free
JSONL writer that completes short writes before another event can begin.
Source inspection shows `app_main` is the only project task that emits
protocol events, so no output mutex is required.

Transport note (measured on this board, IDF v5.5): the USB Serial/JTAG
console `read()` does not block; it returns `-1` while the RX FIFO is
momentarily empty (e.g. between two USB packets of one host write). `fgets`
treats that as EOF and corrupts multi-packet lines, so the firmware assembles
lines byte-by-byte with a bounded empty-read retry instead. The PC-side
bridge likewise never changes the COM port timeout after opening the port
(the change itself corrupts the device RX stream under Windows).

## LCD (Phase 1B, low-risk reuse of accepted bring-up)

Hardware parameters are copied unchanged from the accepted LCD bring-up
(tag `wonder-quest-hw-lcd-accepted`): ST7789 240x240, SPI2 40 MHz, pins
SCLK=21 MOSI=47 DC=43 CS=44, RGB565 big-endian, invert on. On an accepted
new start the LCD renders the fixed label `FIND GREEN` (ASCII reduction of
the canonical Chinese quest text; the 5x7 bitmap font has no CJK glyphs, so
no received text is ever rendered). LCD failure degrades to serial-only.

## GPIO1 button probe (input-only validation)

Probe stage only: validates GPIO1 as a safe active-low momentary button.
The button is wired `GPIO1 -> momentary switch -> GND`; the internal
pull-up holds the pin HIGH at idle and a press pulls it LOW.

- `GPIO_MODE_INPUT`, `GPIO_PULLUP_ENABLE`, interrupts disabled (polled).
- Debounce: the level must be stable LOW for ~30-50 ms before an event.
- Exactly one `BUTTON_PRESSED` event per physical press; `count` is
  monotonic since boot.
- Re-arming requires a stable release; a held or stuck button can never
  produce repeat events.
- The button never accepts input and never changes the quest FSM. While
  FIND_GREEN is inactive a press only emits `BUTTON_PRESSED`; while active,
  each accepted press additionally triggers exactly one camera capture.
  A held button never repeats captures (re-arm requires a stable release).

## GC2145 camera (Phase 2A, accepted bring-up reused unchanged)

Hardware mapping and capture configuration are copied unchanged from the
accepted camera bring-up (tag `wonder-quest-hw-camera-accepted`):

- GC2145 (PID `0x2145`, SCCB `0x3C`), DVP 8-bit: XCLK=15 SDA=4 SCL=5
  D0=11 D1=9 D2=8 D3=10 D4=12 D5=18 D6=17 D7=16 VSYNC=6 HREF=7 PCLK=13,
  PWDN/RESET unwired (-1).
- XCLK 20 MHz (LEDC_TIMER_0 / LEDC_CHANNEL_0), RGB565, 240x240,
  `fb_count=2`, `grab_mode=CAMERA_GRAB_LATEST`, framebuffers in PSRAM.
- Accepted capture-engine restart after init: `set_reg(0xfe,0xff,0x00)`,
  20 ms, `set_reg(0xfe,0xff,0x10)`, 20 ms.

Fail-closed: init error, missing sensor, or PID != 0x2145 leaves the camera
`unavailable` (READY reports it and no capture is ever attempted). Each
capture wait is bounded by the accepted esp32-camera component's internal
4 s limit; a timeout or zero-length frame emits `CAPTURE_ERROR`. Framebuffers
are synchronously visited through a read-only pointer and returned exactly
once inside the capture call before serial output: no pointer or pixel bytes
are transmitted, persisted, or uploaded. Pins, initialization, sensor gate,
restart sequence, frame configuration, and grab mode remain unchanged from
Phase 2A.

## Local deterministic verifier (Phase 2B)

- Exact input: RGB565 high-byte/low-byte, 240x240, 115200 bytes.
- Fixed grid: every fourth pixel from `(2,2)`, 3600 whole-frame samples.
- Central ROI: `[48,192) x [48,192)`, 1296 samples from the same pass.
- Pixel rule, after RGB565 expansion to integer 8-bit channels: `g >= 72`,
  `g-r >= 24`, `g-b >= 24`, channel spread `>= 32`, `10*g >= 14*r`, and
  `10*g >= 13*b`.
- `central_weighted_bp = (3*central_ratio_bp + whole_ratio_bp + 2) / 4`.
- `green_ratio_bp = max(whole_ratio_bp, central_weighted_bp)`.
- `0..800` is `FAIL`, `801..2499` is `UNCERTAIN`, and `2500..10000` is
  `SUCCESS`.

These thresholds are frozen for Phase 2B implementation and synthetic tests
but are not yet claimed as GC2145 field-calibrated thresholds. The verifier
uses no heap allocation, floating point, frame copy, model, or cloud service.

### Bounded camera-channel diagnostic build

The diagnostic build does not change verifier authority or thresholds. For
the same 3600 whole-frame sample coordinates, it aggregates both byte orders:

- `A_BE`: `(buf[0] << 8) | buf[1]` (still the authoritative verifier order)
- `B_LE`: `(buf[1] << 8) | buf[0]` (diagnostic only)

Each `CAMERA_COLOR_DIAG` has the closed fields `count`, `order`,
`sample_count`, `avg_r/g/b`, `max_r/g/b`, `min_r/g/b`, `pass_count`,
`reject_g_low`, `reject_gr_delta`, `reject_gb_delta`, `reject_spread`,
`reject_gr_ratio`, and `reject_gb_ratio`. Reject counters independently count
failure of each frozen pixel condition and may overlap. Only aggregates leave
the framebuffer callback; no raw pixels, frame copy, persistence, upload, or
free-form explanation is allowed.

## Build

Requires ESP-IDF v5.5 (`D:\esp-idf` on this machine), target `esp32s3`.

```bat
cd firmware\task007_fast_demo
idf.py set-target esp32s3
idf.py build
```

Artifact: `build/wonder_quest_task007_fast_demo.bin`.

## Flash policy

Flash only after Owner approval with confirmed COM port / chip identity.
The accepted bring-up projects and TASK-005/006 firmware directories are
never modified by this project.
