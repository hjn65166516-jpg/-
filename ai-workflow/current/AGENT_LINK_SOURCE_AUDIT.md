# AGENT_LINK Source Audit

> Purpose: separate evidence classes. This audit records observations from the local `external/Agent_link/` source tree and the installed Agent Stack skill. It is not a substitute for competition briefing documents or live runtime validation.

## OFFICIAL DOCUMENTED

- The installed `agent-stack-developer` skill identifies the Agent Service API OpenAPI contract as the operation-level source of truth.
- The competition baseline currently selects profile A as the default runtime: `ESP32-S3 -> agent_link -> BLE -> ROROLEE App -> TiDB Agent Stack -> ROROLEE App -> BLE -> ESP32-S3`.
- Profile C is development/test only: `Serial / Mock -> Mock Agent Stack`.

## SOURCE VERIFIED

Observations verified in the local `Agent_link` source tree:

- `agent_link` is an ESP-IDF device-side SDK with BLE and Wi-Fi transport code, capability registration, callbacks, framing, and routing.
- BLE transport uses NimBLE. The source exposes image, ASR, TTS, custom-data, and command-related interfaces.
- Wi-Fi source includes STA/SoftAP provisioning code and an endpoint/token configuration. The source tree alone does not establish competition approval or a live production route.
- Board support includes AIoT BasicV2 (`es8311-voice`, `es8311-asr`, `gc2145-camera`) and ROROLEE board variants; other boards require separate adaptation.

These are source observations only. They must not be rewritten as evidence that the complete competition runtime works.

## RUNTIME VERIFIED

- The `agent_link -> BLE -> ROROLEE App` connection has been confirmed by the project owner.
- Hardware facts confirmed by the owner/real-device check: ESP32-S3, 8 MB PSRAM, 16 MB Flash, and COM15 at the time of testing.

The full camera bring-up and camera-image path remain unverified.

## UNVERIFIED

- Profile B `agent_link Wi-Fi -> TiDB Agent Stack`, including endpoint, credentials, provisioning, and real-device behavior.
- Full Board A camera bring-up, image upload path, retention behavior, and end-to-end delivery.
- Audio, button GPIO, ROROLEE pairing UI, and competition-specific ROROLEE availability/account requirements.
- Live TiDB Agent Stack base URL, project/agent permissions, User API Key, and the exact installed skill/OpenAPI checksum.
- Competition briefing details and the exact allowed bridge/runtime requirements.

## ARCHITECTURAL INFERENCE

- Profile A is the locked V1.3 competition default because it is the documented/confirmed BLE bridge path; the Agent Stack and ROROLEE responsibilities still require live acceptance testing.
- Profile B is an advanced candidate, not the default. Its source-level Wi-Fi implementation must not be treated as a verified TiDB route.
- FastAPI remains an optional Custom Service, Tool, or experiment boundary; it is not the competition default chain.
- `UAK` belongs on the phone/connector/secure-host layer and never enters ESP32. This is an architecture rule, not evidence of a live credential flow.

## Evidence hygiene

Do not use source observations to claim runtime success. Do not use Profile C mocks as evidence that Profile A or B works. Update the status sections when a real-device or live-service test produces reproducible evidence.
