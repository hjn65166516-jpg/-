# TASK-005 — agent_link / ROROLEE Minimal Integration Boundary

- **Status:** GOVERNANCE READY — final implementation approval pending
- **Owner decision:** `DEC-013 — Limited runtime integration waiver for TASK-005`
- **Architecture baseline:** commit `97c482a`, tag `wonder-quest-v1.3-architecture`
- **Domain baseline:** commit `b7ab567`, tag `wonder-quest-task-002-accepted`
- **Application Ports baseline:** commit `b94e4a3`, tag `wonder-quest-task-003-accepted`
- **TASK-004 baseline:** commit `9d02353`
- **Camera baseline:** commit `77dbb87`, tag `wonder-quest-hw-camera-accepted`
- **Stop line:** update governance only in the current step; do not implement, build, flash, or begin TASK-006 until separately approved

## Goal

Prove the minimum real-device communication path through the official competition transport:

```text
ESP32-S3
→ agent_link
→ BLE
→ ROROLEE App
→ BLE
→ agent_link
→ ESP32-S3
```

The only semantic proof allowed in Phase 1 is:

```text
DEVICE_HELLO
→ APP_PING
→ DEVICE_PONG
```

This is a transport/runtime proof, not a full Wonder Quest integration. The three
strings are short TASK-005 test payloads and must not be added to Domain or treated
as reusable business contracts.

## Owner / Lead Decisions

### Limited freeze waiver

`DEC-013` grants a narrow waiver for this task only. It does not generally lift the
Architecture Migration freeze. The waiver permits one separate minimal ESP-IDF
firmware project, byte-for-byte vendoring of the audited `agent_link` component,
build/flash, ROROLEE discovery and binding validation, BLE lifecycle observation,
and the single semantic proof defined above.

Implementation remains blocked until the Owner gives final implementation approval
after reviewing this task card and the governance diff.

The following remain frozen:

- Agent Stack and `AgentStackPort` adapters;
- HTTP, authentication, headers, NDJSON, or live cloud calls;
- TiDB;
- FIND_GREEN or TASK-004 integration;
- Camera image upload, Cloud Vision, or MOSS;
- production Safety;
- composite Camera/LCD/Audio firmware;
- backend Domain or Application changes;
- TASK-006 and all later work.

### Source reproducibility

The current `external/Agent_link` directory is ignored by the repository and is not
part of the accepted Git baseline. It must not remain an implicit build dependency.

Read-only audit evidence for the current source snapshot:

- whole `external/Agent_link` snapshot: 81 files;
- whole-tree manifest SHA-256:
  `86fdddd10bfbb0a3790bac2205f603d464911d8590a65240cc63adc7a91f6b76`;
- audited `components/agent_link` snapshot: 17 files;
- component manifest SHA-256:
  `8bb11e14ea505397988dd8e73564078d9e5ae347d47e36872cbdbb4f4946e575`;
- upstream `LICENSE` SHA-256:
  `c70802054f21efb67fcc376b495fb66c1c5aadac49abbc0e0393d4400a4116e2`.

The manifest algorithm is deterministic: sort files by normalized relative path,
compute the lowercase SHA-256 for each file, join each
`relative/path<TAB>sha256` line with LF, UTF-8 encode the resulting text, then
SHA-256 the complete manifest text.

Implementation may copy the audited component byte-for-byte only into:

```text
firmware/task005_agent_link_rorolee_min/components/agent_link/
```

Before any source is compiled:

1. generate a per-file source manifest for the 17 audited component files;
2. copy the component without transforming line endings or encoding;
3. generate the same manifest for the destination;
4. compare file count, relative paths, per-file hashes, and aggregate hash;
5. stop immediately if any value differs.

No file under `external/Agent_link` may be modified. No vendored SDK file may be
patched during TASK-005. `THIRD_PARTY_SOURCE.md` must record source provenance,
license, all hashes, the manifest algorithm, and the comparison result. The
upstream license text must be retained with the vendored project.

### Board/profile boundary

The current ESP32-S3 AIoT BASIC hardware matches the source-audited Board A
`gc2145-camera` pin profile and not the differently wired `rorolee-basic` board.
TASK-005 must not select either complete board example: the full
`gc2145-camera` profile would bring Camera/LCD dependencies into a transport-only
test, while `rorolee-basic` is the wrong board.

The task uses only the standalone `agent_link` component in a new minimal
`esp32s3` project. It must not initialize LCD, Camera, Audio, SD, LED, buttons, or
other GPIO feature logic.

### Capability declaration

Hardware capability bits must describe actual initialized hardware. They must not
be set merely to cause ROROLEE to expose a control.

For the pure transport proof, the initial configuration uses the minimum honest
declaration, `caps=0`, together with one explicitly test-only Generic I/O OUT
endpoint for `APP_PING`. The endpoint description must identify it as a transport
test command, not a physical actuator. This narrow endpoint is authorized only by
this task and does not establish a general device-control contract.

Do not fall back to `AGENT_CAP_ACTUATOR`, `AGENT_CAP_SENSOR`, or any other false
hardware bit if ROROLEE rejects `caps=0` or hides Generic I/O. Stop and report:

```text
BLOCKED_BY_ROROLEE_RUNTIME
```

### ROROLEE-first runtime gate

ROROLEE is the acceptance endpoint. A generic BLE utility may assist diagnosis but
must not substitute for ROROLEE evidence.

Before attempting `APP_PING` or `DEVICE_PONG`, runtime evidence must prove all of:

1. the official ROROLEE App is available;
2. an official discovery/binding entry exists;
3. ROROLEE detects and connects the device;
4. the peer subscribes to event characteristic `0xFFC4`;
5. the agent_link Generic I/O manifest is sent;
6. ROROLEE exposes a real supported control path for the test OUT endpoint;
7. `AGENT_EVT_CUSTOM` output is observable in ROROLEE, or another source-defined
   ROROLEE-visible event path is proven before changing the task design.

If any required step depends on unavailable account permission, QR code, product
registration, cloud configuration, Agent Stack, undocumented credentials, or UI
behavior that cannot be reached, stop at that exact point with
`BLOCKED_BY_ROROLEE_RUNTIME`.

Do not create a custom BLE phone app, use nRF Connect as acceptance evidence,
connect Agent Stack to bypass the block, or invent a private command ID.

### READY semantics

The current BLE source sets `AGENT_STATE_READY` when the physical BLE connection
is established, while the public enum comment describes READY as encrypted and
handshake-complete. The current source also states that the control protocol is
plaintext and has no encryption gate.

Therefore `AGENT_STATE_READY` alone is not evidence of:

- encryption;
- capability handshake completion;
- `0xFFC4` subscription;
- notification readiness;
- Generic I/O manifest receipt;
- successful ROROLEE control.

Runtime evidence must separately record BLE GAP connection, the SDK state callback,
`0xFFC4` subscription, manifest-sent log, and each actual semantic message observed.

### Source-defined semantic mapping

No new wire envelope or command ID may be allocated.

- `DEVICE_HELLO` uses
  `agent_link_push_event(AGENT_EVT_CUSTOM, ...)` with the exact short UTF-8
  payload `DEVICE_HELLO`.
- `APP_PING` uses one source-defined Generic I/O OUT endpoint and the SDK's
  existing actuator dispatch path. Its exact UTF-8 semantic payload is
  `APP_PING`.
- The actuator callback validates the endpoint and payload, records the event,
  enqueues the response work, and returns without blocking.
- A small firmware worker sends `DEVICE_PONG` through
  `agent_link_push_event(AGENT_EVT_CUSTOM, ...)` with the exact UTF-8 payload
  `DEVICE_PONG`.

The test endpoint identifier and description are application configuration within
the SDK manifest, not new Domain types or wire commands. They must stay scoped to
this test firmware.

### Payload, ordering, and retry policy

- Payloads are the exact short UTF-8 strings above.
- Record the negotiated ATT MTU before accepting the run.
- Do not rely on control-frame fragmentation.
- Each semantic send is one-shot within a test run.
- Do not automatically retry a failed, interrupted, congested, or ambiguous write.
- A return code or observation that cannot prove delivery is not success.
- `DEVICE_HELLO` is valid only when logs prove that `0xFFC4` subscription and
  manifest send occurred before it. Because the public API lacks a distinct
  notify-ready callback, a one-shot delayed test send may be used, but the runtime
  log order remains authoritative. An incorrectly ordered run is invalid evidence,
  not permission for an automatic retry loop.

## Source-derived integration facts

Every claim must retain one of these evidence labels:

- `OFFICIAL DOCUMENTED`
- `SOURCE VERIFIED`
- `RUNTIME VERIFIED`
- `UNVERIFIED`
- `ARCHITECTURAL INFERENCE`

Current audit findings:

| Topic | Finding | Classification |
|---|---|---|
| Board support | Board A source includes the matching `gc2145-camera` profile; `rorolee-basic` is differently wired | OFFICIAL DOCUMENTED / SOURCE VERIFIED |
| Initialization | `agent_link_config_t`, `agent_link_init`, `agent_link_start`, `agent_link_stop`, `agent_link_state` | SOURCE VERIFIED |
| BLE identity | fixed identity UUID, connectable advertising, configured device name | SOURCE VERIFIED |
| BLE control service | service `0xFFC0`; command/response characteristic `0xFFC1`; event characteristic `0xFFC4` | SOURCE VERIFIED |
| Link-ready path | `0xFFC4` subscription invokes the internal ready hook and manifest send | SOURCE VERIFIED |
| Framing | six-byte control header with SDK-defined command/response/event message types | SOURCE VERIFIED |
| Device event | `agent_link_push_event` and `AGENT_EVT_CUSTOM=0x64` are implemented, best-effort, without resend guarantee | SOURCE VERIFIED |
| App command | Generic I/O OUT endpoint dispatch uses the source-defined actuator command path | SOURCE VERIFIED |
| ROROLEE Generic I/O UI | no local runtime proof currently exists | UNVERIFIED |
| Payload limits | input buffer and several internal limits are visible, but the practical ROROLEE control payload limit depends on negotiated ATT MTU | SOURCE VERIFIED / RUNTIME UNVERIFIED |
| Connection state | source reports READY on BLE connection despite the stronger public enum description | SOURCE VERIFIED |
| Extra ROROLEE binding identifiers | source confirms device name and BLE identity; account, QR, registration, and product configuration needs are unknown | UNVERIFIED |
| Component integration | standalone ESP-IDF component; declared IDF requirement is `>=5.0` | OFFICIAL DOCUMENTED / SOURCE VERIFIED |
| ESP-IDF 5.5.4 compatibility | constraint appears compatible but has not been built in this task | ARCHITECTURAL INFERENCE / RUNTIME UNVERIFIED |

## Planned files

Governance files approved in the preparation step:

```text
DECISIONS.md
ai-workflow/current/TASK-005.md
```

Firmware files allowed only after final implementation approval:

```text
firmware/task005_agent_link_rorolee_min/
├── CMakeLists.txt
├── sdkconfig.defaults
├── README.md
├── THIRD_PARTY_SOURCE.md
├── LICENSE.agent_link
├── RUNTIME_VALIDATION_REPORT.md       # written from actual validation evidence
├── main/
│   ├── CMakeLists.txt
│   └── app_main.cpp
└── components/
    └── agent_link/                    # exact audited 17-file copy; no edits
        ├── CMakeLists.txt
        ├── idf_component.yml
        ├── README.md
        ├── include/
        ├── portal/
        └── src/
```

No other production, backend, firmware, simulator, test, architecture, or hardware
bring-up file is in scope. If ESP-IDF requires an additional project-local file,
stop and request scope approval before adding it.

## Implementation outline

After final implementation approval only:

1. verify the approved baselines, branch, working tree, and accepted bring-up refs;
2. regenerate and compare the audited source manifest;
3. copy the component byte-for-byte and prove the destination manifest matches;
4. create the standalone `esp32s3` ESP-IDF project;
5. configure BLE/NimBLE and `caps=0`, without board peripheral drivers;
6. register one static, test-only Generic I/O OUT endpoint;
7. initialize and start agent_link, recording every `esp_err_t` result;
8. implement a one-shot `DEVICE_HELLO`, non-blocking `APP_PING` callback, and
   queued one-shot `DEVICE_PONG` response;
9. build and flash only the minimal project;
10. run the ROROLEE-first Gate before attempting the response path;
11. write the runtime report from observed evidence;
12. stop without starting TASK-006 or any cloud/application integration.

## Acceptance Criteria

- **AC-501:** DEC-013 and this task card explicitly preserve the general migration freeze and require final Owner implementation approval.
- **AC-502:** the current Board A profile is source-audited, and neither the wrong `rorolee-basic` profile nor the full Camera/LCD example is used.
- **AC-503:** the ignored source snapshot, audited 17-file component snapshot, license, manifest algorithm, and hashes are recorded.
- **AC-504:** the vendored component contains exactly the audited 17 relative paths and matches every source file hash and aggregate component manifest hash.
- **AC-505:** `external/Agent_link` and every vendored agent_link source file remain byte-for-byte unchanged.
- **AC-506:** the new firmware is an independent minimal ESP-IDF `esp32s3` project and does not initialize LCD, Camera, Audio, SD, LED, buttons, or GPIO feature logic.
- **AC-507:** accepted LCD and Camera bring-up projects, Known-Good configurations, commits, and tags remain unchanged.
- **AC-508:** no backend Domain, Application Ports, TASK-004 production behavior, FastAPI route, or backend runtime file changes.
- **AC-509:** the component and minimal firmware clean-build successfully under ESP-IDF 5.5.4.
- **AC-510:** firmware flashes successfully through a runtime-discovered USB-Serial/JTAG port; no COM port is hardcoded in source or Domain/Application configuration.
- **AC-511:** firmware boots without abort and records successful agent_link initialization/start results and BLE advertising state.
- **AC-512:** the official ROROLEE App is available and exposes an official device discovery/binding entry.
- **AC-513:** ROROLEE detects and connects the device; generic BLE utilities are not used as substitute acceptance evidence.
- **AC-514:** evidence separately records BLE GAP connected, SDK state, `0xFFC4` subscription, and manifest sent; READY alone is not accepted as proof.
- **AC-515:** `caps=0` and the test-only endpoint do not misrepresent a physical hardware capability; any requirement for a false or undocumented capability produces `BLOCKED_BY_ROROLEE_RUNTIME`.
- **AC-516:** ROROLEE exposes a supported Generic I/O OUT control path and can observe `AGENT_EVT_CUSTOM`, otherwise the task stops with `BLOCKED_BY_ROROLEE_RUNTIME`.
- **AC-517:** one `DEVICE_HELLO` is observed in ROROLEE after subscription/manifest readiness, using `AGENT_EVT_CUSTOM` and the exact UTF-8 payload.
- **AC-518:** one `APP_PING` is issued through the source-defined Generic I/O OUT/actuator path and observed by the ESP32 callback.
- **AC-519:** the callback is short/non-blocking, validates the exact endpoint/payload, queues response work, and does not perform the response send inline.
- **AC-520:** one `DEVICE_PONG` is observed in ROROLEE through `AGENT_EVT_CUSTOM`, completing the ordered semantic proof.
- **AC-521:** no new wire command ID, GATT service, characteristic, private framing, custom phone app, or Agent Stack bypass is introduced.
- **AC-522:** ATT MTU and all send return codes are recorded; payloads remain short, no fragmentation is assumed, no automatic write retry occurs, and ambiguous delivery is not reported as success.
- **AC-523:** the device completes the round trip and remains under observation for at least five minutes without crash, WDT, abort, heap corruption, or unexpected reboot.
- **AC-524:** after an intentional disconnect, the device's return to advertising is observed.
- **AC-525:** the task has no Agent Stack, HTTP/auth/NDJSON, TiDB, FIND_GREEN, Camera upload, Cloud Vision, MOSS, production Safety, composite firmware, or TASK-006 dependency.
- **AC-526:** the runtime report classifies every material claim as `RUNTIME VERIFIED`, `BLOCKED_BY_ROROLEE_RUNTIME`, `FAIL`, or still `UNVERIFIED`, and does not promote source evidence to runtime evidence.
- **AC-527:** after validation the task stops for Owner review without committing unless separately instructed and without starting TASK-006.

## Exact first physical test procedure

1. Confirm final Owner implementation approval and verify DEC-013 remains current.
2. Record current branch, HEAD, working-tree status, toolchain version, accepted
   software/hardware refs, and hashes of protected backend/bring-up paths.
3. Regenerate the 17-file source manifest and compare it with the task-card hash.
   Stop on any mismatch.
4. Copy the component byte-for-byte, regenerate the destination manifest, and stop
   on any path, count, byte, or hash difference.
5. Record ROROLEE App version, phone model, OS version, login availability, and BLE
   permission state without exposing account secrets.
6. Inspect the official ROROLEE discovery/binding flow first. Stop with
   `BLOCKED_BY_ROROLEE_RUNTIME` if it requires an unavailable account permission,
   QR, registration, cloud configuration, Agent Stack, or undocumented credential.
7. Activate ESP-IDF 5.5.4, select `esp32s3`, and clean-build the independent project.
8. Discover the actual USB-Serial/JTAG port, flash the firmware, and start an ESP-IDF
   monitor. Serial is diagnostic only and does not carry the semantic messages.
9. Record reset reason, boot result, relevant heap metrics, agent_link init/start
   return values, and advertising log.
10. Use ROROLEE to detect and connect the device. Record BLE GAP connection and SDK
    state separately.
11. Wait for and record `0xFFC4` subscription and manifest-sent evidence. Stop if
    either is absent.
12. Confirm ROROLEE exposes the test Generic I/O OUT control and an observable
    source-defined event path. Stop if either is absent or depends on Agent Stack.
13. Record negotiated ATT MTU.
14. Send `DEVICE_HELLO` once. Accept it only if ROROLEE observes it and logs prove
    subscription/manifest occurred first. Do not automatically retry.
15. Send `APP_PING` once from the ROROLEE control path. Record the callback evidence.
16. Let the queued worker send `DEVICE_PONG` once. Record the ROROLEE observation and
    the ordered timestamps for the full semantic proof.
17. Observe the connected device for at least five minutes for crash, WDT, abort,
    heap corruption, or unexpected reset.
18. Disconnect through ROROLEE and observe the return to advertising.
19. Write the runtime report with redacted evidence, exact Gate result, and all
    remaining unknowns.
20. Stop. Do not connect Agent Stack, merge other hardware, modify backend code, or
    begin TASK-006.

## Mandatory stop conditions

Stop without a workaround when any of these occurs:

- audited source or copied-component manifest mismatch;
- need to edit vendored agent_link source;
- need to add an unapproved project or production file;
- need to advertise a false or undocumented hardware capability;
- official ROROLEE App is unavailable;
- no official discovery/binding entry exists;
- binding requires unavailable permission, QR, registration, cloud configuration,
  Agent Stack, or undocumented credentials;
- ROROLEE cannot connect, subscribe to `0xFFC4`, receive the manifest, expose the
  Generic I/O OUT control, or observe the source-defined output event;
- satisfying the semantic proof would require a private command ID, custom phone
  app, nRF Connect acceptance substitution, Agent Stack, or a changed SDK;
- a send result is ambiguous;
- crash, WDT, abort, corruption, or unexpected reset occurs.

ROROLEE prerequisite failures are classified exactly as:

```text
BLOCKED_BY_ROROLEE_RUNTIME
```

Build/source defects are `FAIL`, not ROROLEE blocks. Untested later steps remain
`UNVERIFIED`; they must not be reported as passed.

## Explicit deferred scope

- Agent Stack, AgentStackPort adapter, HTTP, auth, headers, NDJSON, or cloud calls;
- ROROLEE-to-Agent-Stack binding and cloud routing;
- FIND_GREEN, Quest delivery, VerifyResult, FSM, rewards, or World updates;
- TiDB, SQL, ORM, repository adapters, or persistent state;
- Camera frame capture/upload, video, image handling, Cloud Vision, HSV/OpenCV, or MOSS;
- LCD, Camera, Audio, microphone, speaker, ASR, TTS, SD, LED, button, or GPIO feature integration;
- composite Wonder Quest firmware;
- production Safety or permissions architecture;
- custom BLE mobile applications or alternative acceptance clients;
- reliable-delivery protocol, acknowledgement layer, fragmentation, automatic retry, replay recovery, or idempotency;
- backend Domain/Application/Ports changes, FastAPI routes, simulator work, and TASK-006+.

## Validation and reporting

After final implementation approval, validation must include:

- source/destination per-file and aggregate manifest comparison;
- protected baseline hash comparison;
- clean ESP-IDF 5.5.4 build;
- flash and boot evidence;
- ROROLEE-first Gate evidence;
- separate GAP/state/subscription/manifest/message evidence;
- ATT MTU and API return-code evidence;
- ordered semantic round-trip evidence;
- five-minute stability observation and disconnect/re-advertise evidence;
- forbidden-scope and secret scans;
- `git status`, `git diff --check`, `git diff --stat`, and untracked-file inventory;
- AC-501 through AC-527 evidence matrix.

Do not claim PASS unless the complete
`DEVICE_HELLO → APP_PING → DEVICE_PONG` sequence is observed through ROROLEE.
If the ROROLEE-first Gate blocks, report the exact stage reached and stop without
attempting later steps.
