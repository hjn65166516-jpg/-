# TASK-005 agent_link / ROROLEE minimal firmware

This standalone ESP-IDF project exists only to validate the approved TASK-005
runtime boundary:

```text
ESP32-S3 -> agent_link -> BLE -> ROROLEE -> BLE -> agent_link -> ESP32-S3
```

It does not initialize LCD, Camera, Audio, SD, LEDs, buttons, or GPIO feature
logic. It does not contain Agent Stack, HTTP, authentication, NDJSON, TiDB,
FIND_GREEN, cloud vision, or backend code.

## Build and flash

Use ESP-IDF 5.5.4 and discover the active USB-Serial/JTAG port at runtime:

```powershell
idf.py set-target esp32s3
idf.py build
idf.py -p <confirmed-port> flash monitor
```

Do not hardcode a COM port in this project.

## Runtime evidence order

Acceptance requires separate evidence for:

1. BLE GAP connection;
2. SDK state callback;
3. ROROLEE subscription to `0xFFC4`;
4. agent_link manifest sent;
5. `DEVICE_HELLO` observed by ROROLEE;
6. `APP_PING` delivered through the Generic I/O OUT endpoint;
7. `DEVICE_PONG` observed by ROROLEE.

`AGENT_STATE_READY` alone is not channel-readiness evidence. The HELLO send is
one-shot after a short delay; logs must show `0xFFC4` subscription and manifest
delivery occurred first. No write is automatically retried.

The firmware uses `caps=0`. If ROROLEE needs a false hardware capability, an
unavailable account permission, QR code, product registration, cloud setup,
Agent Stack, or undocumented credential, stop with
`BLOCKED_BY_ROROLEE_RUNTIME`.
