# TASK-006 — DeviceAction → ROROLEE Capability & Downlink Contract Gate

- **Status:** SCREEN GATE BLOCKED — governance/capability conclusions recorded; no production implementation authorized
- **Task class:** governance / capability / contract investigation
- **Owner approval:** governance artifacts plus the concluded SCREEN-only Runtime Gate; no production adapter
- **Architecture baseline:** commit `97c482a`, tag `wonder-quest-v1.3-architecture`
- **Domain baseline:** commit `b7ab567`, tag `wonder-quest-task-002-accepted`
- **Application Ports baseline:** commit `b94e4a3`, tag `wonder-quest-task-003-accepted`
- **TASK-004 baseline:** commit `9d02353`, tag `wonder-quest-task-004-accepted`
- **TASK-005 runtime-proof baseline:** commit `2a0e21a`, tag `wonder-quest-task-005-runtime-proof`
- **TASK-005 strict result:** `FAIL — AGENT_LINK_NOTIFY_READINESS_CONTRACT_GAP`
- **ROROLEE feasibility result:** `PASS_WITH_CONTRACT_GAP`
- **Current Layer-2 Gate verdict:** `BLOCKED_BY_ROROLEE_APPLICATION_DOWNLINK_CONTRACT`
- **SCREEN Runtime Gate verdict:** `BLOCKED_BY_USER_SCOPED_SCREEN_ENDPOINT_CONTRACT`
- **Open technical debt:** `AL-001`, `AL-002`

## Purpose

Determine, with explicit evidence discipline, whether the accepted Application
`DeviceTransport` semantics can eventually map onto an official ROROLEE /
agent_link downlink without inventing an architecture, authority path, API, or
wire protocol.

TASK-006 completes when a credible mapping, capability, and contract verdict
exists. It does not implement a production `DeviceTransport` adapter.

## Evidence vocabulary

Every material claim in this task uses one of these labels:

- **OFFICIAL DOCUMENTED:** stated by an applicable official public contract or
  competition-owned document.
- **SOURCE VERIFIED:** directly established by the audited agent_link source.
- **RUNTIME VERIFIED:** observed on the accepted ESP32-S3 / official ROROLEE path.
- **ARCHITECTURAL INFERENCE:** a design consequence, not an official/runtime fact.
- **UNVERIFIED:** insufficient official, source, or runtime evidence.
- **DEFERRED:** deliberately outside this task or blocked by a prerequisite.

Source evidence must not be promoted to runtime evidence. Absence of a public
document in the current investigation does not prove that an interface does not
exist.

## Closed DeviceAction set

The TASK-002 set is immutable:

- `SHOW_QUEST`
- `SHOW_VERIFYING`
- `SHOW_SUCCESS`
- `SHOW_HINT`
- `PLAY_TTS`
- `LED_STATE`
- `WORLD_REFRESH`

TASK-006 adds no Action, field, enum, wrapper, or payload model.

## Seven-action mapping matrix

| DeviceAction | Application semantic intent | Candidate official transport surface | Device/local execution responsibility | Evidence level | Current implementability | Deferred/open issue |
|---|---|---|---|---|---|---|
| `SHOW_QUEST` | Present the current Quest text | USER-scoped Generic I/O `screen0`, STR through SDK-defined `0x33` | ESP32 LCD renderer | transport mechanism **SOURCE VERIFIED**; unique USER endpoint **BLOCKED by AL-002**; business use **UNVERIFIED** | Not implementable while Layer 2 and AL-002 remain open | Plain text may terminate subtype/action-id semantics; the governed reduction is undecided |
| `SHOW_VERIFYING` | Present deterministic verifying text | USER-scoped Generic I/O `screen0`, STR through SDK-defined `0x33` | ESP32 LCD renderer | transport mechanism **SOURCE VERIFIED**; unique USER endpoint **BLOCKED by AL-002**; business use **UNVERIFIED** | Same Layer-2 and AL-002 blocks | Same possible subtype/action-id reduction |
| `SHOW_SUCCESS` | Present deterministic success text | USER-scoped Generic I/O `screen0`, STR through SDK-defined `0x33` | ESP32 LCD renderer | transport mechanism **SOURCE VERIFIED**; unique USER endpoint **BLOCKED by AL-002**; business use **UNVERIFIED** | Same Layer-2 and AL-002 blocks | Same possible subtype/action-id reduction |
| `SHOW_HINT` | Present deterministic hint text | USER-scoped Generic I/O `screen0`, STR through SDK-defined `0x33` | ESP32 LCD renderer | transport mechanism **SOURCE VERIFIED**; unique USER endpoint **BLOCKED by AL-002**; business use **UNVERIFIED** | Same Layer-2 and AL-002 blocks | Same possible subtype/action-id reduction |
| `PLAY_TTS` | Request spoken rendering of supplied text | No verified text-to-TTS downlink mapping; SDK audio callback consumes PCM/audio stream | TTS responsibility undecided; ESP32 audio playback is not implemented here | PCM callback **SOURCE VERIFIED**; text-to-PCM responsibility **UNVERIFIED** | **DEFERRED** | Do not map Domain text directly to a PCM callback |
| `LED_STATE` | Render one of `IDLE/ACTIVE/SUCCESS/ERROR` | USER-scoped Generic I/O `led0`, RGB through SDK-defined `0x33` is only a candidate | ESP32 LED renderer after hardware acceptance and an approved state-to-output policy | `led0` mechanism **SOURCE VERIFIED**; hardware/runtime and semantic mapping **UNVERIFIED** | **DEFERRED** | Domain state is not RGB; physical LED is not independently accepted |
| `WORLD_REFRESH` | Request the governed World presentation to refresh | No verified official surface | **UNDECIDED** | **UNVERIFIED / DEFERRED** | **DEFERRED** | Must not pre-decide ESP32 cache, App UI, LCD redraw, backend sync, or World projection ownership |

An Application Action need not remain byte-for-byte isomorphic at every lower
layer. A semantic reduction is acceptable only if business-relevant meaning and
required correlation are preserved, the field-termination boundary is explicit,
and the Owner approves any loss. For example, reducing `SHOW_SUCCESS` to
`screen0(value=text)` is not automatically lossless merely because the final
device operation is text rendering.

## P0 authority boundary

Every Wonder Quest Generic I/O endpoint capable of causing a business
`DeviceAction` or physical/device output must explicitly declare:

```c
audience = AGENT_AUD_USER
```

`AGENT_AUD_AI` is the zero/default value and may expose an endpoint to Agent/LLM
tool derivation. Defaulting is therefore prohibited for Wonder Quest business or
hardware execution endpoints.

Allowed authority chain:

```text
LLM recommendation/content
→ deterministic Application
→ closed DeviceAction
→ approved integration mapping
→ device execution
```

Forbidden authority chain:

```text
LLM
→ MCP/tool
→ 0x33
→ GPIO/display/actuator directly
```

`audience` belongs to the integration/manifest layer. It must not be added to a
Domain `DeviceAction`. Business endpoints must not be made AI-callable merely to
unlock a convenient cloud path.

### Current synthetic endpoint behavior

The audited SDK defines synthetic `screen0` and `led0` descriptors but omits the
`audience` member from their aggregate initializers. C/C++ zero-initialization
therefore sets it to `AGENT_AUD_AI`. The SDK registers these descriptors when the
matching capability bit and output callback are present and no endpoint with the
same ID already exists. This behavior is **SOURCE VERIFIED** and is not directly
acceptable for Wonder Quest business mapping.

### USER-endpoint mitigation Gate result

The isolated SCREEN Gate tested public registration of an explicit USER-scoped
`screen0` after `agent_link_init()` and before `agent_link_start()`. The result
invalidated the proposed mitigation for the tested public lifecycle:

1. `agent_link_init()` first registered synthetic `screen0` as registry item 0;
2. the explicit USER `screen0` was appended as registry item 1;
3. `agent_link_register_io()` returned `ESP_OK` rather than rejecting or
   replacing the duplicate;
4. `agent_link_start()` reported `io=2`.

The source explains the result: synthetic registration occurs inside
`agent_link_init()`, while the public registration function has no duplicate-ID
rejection or replace/override semantics. The duplicate registration is
**SOURCE VERIFIED** and **RUNTIME VERIFIED**.

The ambiguous manifest was deliberately not exposed to ROROLEE. No endpoint
renaming, SDK patch, capability workaround, or AI-authority acceptance was
attempted. The Gate result is:

```text
BLOCKED_BY_USER_SCOPED_SCREEN_ENDPOINT_CONTRACT
```

This result is recorded as `AL-002 — agent_link synthetic endpoint
authority/override contract gap`. It is not a BLE, LCD, ROROLEE, or Generic I/O
transport failure.

## Four-layer boundary

```text
Layer 1 — Domain / Application
DeviceAction + DeviceTransport.send_action(...)
        │
        ▼
Layer 2 — Connector / Application Downlink Contract
Missing official programmable path from Application logic
to the bound ROROLEE/device context
        │
        ▼
Layer 3 — ROROLEE / agent_link transport
Official Generic I/O 0x33 or another documented official surface
        │
        ▼
Layer 4 — Firmware execution
Semantic dispatcher / renderer → LCD / Audio / LED / approved local behavior
```

Hard rule:

```text
Application DeviceAction
≠ BLE command
≠ ROROLEE UI action
≠ ESP32 local hardware action
```

These layers must not be collapsed.

## Application-to-ROROLEE downlink verdict

The accepted runtime evidence proves official ROROLEE manual control through
Generic I/O `0x33`, not a PC/Application-callable Layer-2 interface. The current
official/source investigation has not verified a Connector API, Custom Service,
cloud API, or other programmable path that lets Application logic select a bound
device and invoke a USER-scoped endpoint with documented auth, ACK, error,
delivery, retry, idempotency, and payload semantics.

The current verdict is therefore:

```text
BLOCKED_BY_ROROLEE_APPLICATION_DOWNLINK_CONTRACT
```

The manual ROROLEE I/O Console is not production `DeviceTransport` evidence. If
the only real Application downlink requires Agent Stack, record that dependency
and stop; Agent Stack must not be implemented in TASK-006. Detailed evidence and
open questions are in
`docs/investigations/rorolee-downlink-contract.md`.

## DeviceTransport status

Do not modify the accepted Port:

```python
async def send_action(self, action: DeviceAction) -> None: ...
```

It is an Application semantic output boundary. It does not imply BLE, direct
ROROLEE access, a delivery ACK, retry, idempotency, queueing, offline behavior,
or a device-execution receipt. Do not invent result/error types until an official
downlink contract is verified.

## Runtime capability Gates

The Owner-authorized SCREEN-only Runtime Gate has concluded. No further SCREEN
workaround, LED Gate, production adapter, or other runtime Gate is authorized.

### Gate 6A — SCREEN capability Gate

**Final result:** `BLOCKED_BY_USER_SCOPED_SCREEN_ENDPOINT_CONTRACT`.

| Gate evidence | Result | Classification |
|---|---|---|
| isolated firmware build and flash | PASS | **RUNTIME VERIFIED** |
| only `AGENT_CAP_SCREEN` declared | PASS; runtime `caps=0x0004` | **RUNTIME VERIFIED** |
| audited agent_link snapshot | 17 files, byte-identical | **SOURCE VERIFIED** |
| accepted LCD initialization | PASS | **RUNTIME VERIFIED** |
| synthetic `screen0` registration | registry item 0 during `agent_link_init()` | **RUNTIME VERIFIED** |
| explicit USER `screen0` registration | registry item 1; duplicate accepted | **RUNTIME VERIFIED** |
| ROROLEE connection | not attempted after mandatory stop | **NOT TESTED** |
| manifest acceptance | not exposed | **NOT TESTED** |
| USER control | not exercised | **NOT TESTED** |
| `SCREEN_GATE_OK` callback | not exercised | **NOT TESTED** |
| `SCREEN_GATE_OK` LCD render | not exercised | **NOT TESTED** |
| retry | none | **RUNTIME VERIFIED** |

The NOT TESTED items are not failures. The Gate stopped because the SDK/public
API could not establish one canonical USER-only `screen0` without an unapproved
workaround. It does not prove or disprove the downstream ROROLEE screen runtime.

### Gate 6B — LED capability Gate

**Planning readiness:** NO. It is blocked until independent hardware proof.

Before declaring `AGENT_CAP_LED`, verify that a physical controllable LED exists,
identify its correct control path, and pass a local runtime test. Screen backlight
or arbitrary GPIO must not be treated as LED evidence. Only after that acceptance
may a separate USER-scoped `led0` ROROLEE Gate be proposed. SCREEN and LED must
not be combined merely to exercise SDK behavior.

## Open technical debt

### AL-001

`AL-001 — agent_link notify-readiness public contract gap` remains open and is
specified in `docs/technical-debt/AL-001.md`.

TASK-006 must not require an unsolicited action immediately after connection.
It must not use a fixed delay, log parsing, a speculative/probe send, Core ready
callback replacement, retry-until-success, or an unapproved SDK patch.

### AL-002

`AL-002 — agent_link synthetic endpoint authority/override contract gap` is OPEN
and specified in `docs/technical-debt/AL-002.md`.

It records that `AGENT_CAP_SCREEN` creates an SDK-owned synthetic `screen0` with
default AI audience, while the public registration API neither overrides it nor
rejects the duplicate explicit USER endpoint. No production screen mapping is
approved until an official public contract provides one unique USER-only
endpoint with deterministic manifest identity.

## Inbound gap

The verified and missing portions are:

```text
ESP32 → FFC4 / AGENT_EVT_CUSTOM → ROROLEE    RUNTIME VERIFIED
ROROLEE → Application                         UNVERIFIED
```

TASK-006 records but does not implement this gap. It must not create an
`InboundDeviceEventPort`, `DeviceEventSource`, `receive_event()`, Application
callback registration, Domain input union, or raw wire envelope. Raw `0x64`,
FFC4, BLE frames, and SDK payloads must not enter Domain/Application.

If later work genuinely needs inbound Application semantics, stop for a separate
Owner-approved contract task.

## Audited source snapshot

The TASK-005 vendored agent_link snapshot is read-only:

- file count: 17;
- aggregate manifest SHA-256:
  `8bb11e14ea505397988dd8e73564078d9e5ae347d47e36872cbdbb4f4946e575`.

Reproducible aggregation rule:

1. recursively enumerate only the 17 component files;
2. normalize each relative path separator to `/`;
3. compute each file's lowercase SHA-256 hex digest;
4. sort by normalized relative path using ordinal case-insensitive ordering
   (equivalent to casefold-based ordering for these ASCII paths);
5. format each entry as `relative/path<TAB>sha256`;
6. join entries with LF, with no trailing LF;
7. UTF-8 encode without BOM and SHA-256 the resulting manifest bytes.

This rule reproduces the recorded aggregate. Ordinal case-sensitive ordering
does not reproduce it. Vendored SDK files must not be modified.

## Approved artifacts and production prohibition

TASK-006 governance artifacts are:

- `ai-workflow/current/TASK-006.md`;
- `docs/technical-debt/AL-001.md`;
- `docs/technical-debt/AL-002.md`;
- `docs/investigations/rorolee-downlink-contract.md`.

The separately approved SCREEN-only Runtime Gate created the isolated test-only
firmware under `firmware/task006_screen_gate/`. It is Gate evidence, not a
production dispatcher or `DeviceTransport` implementation. The blocked result
does not authorize further firmware workarounds.

It must not create `backend/app/connectors/**`, `backend/app/adapters/**`, a
production `RoroleeDeviceTransport`, a production firmware dispatcher, a new
FastAPI route, an Agent Stack integration, or a placeholder production file.

A production adapter proposal is allowed only after an official programmable
downlink is verified, required capability Gates pass, and the Owner separately
approves an implementation phase.

## Acceptance Criteria

- **AC-601:** trusted baseline commits and tags are recorded accurately.
- **AC-602:** TASK-002 Domain remains unchanged.
- **AC-603:** TASK-003 Application Ports remain unchanged.
- **AC-604:** TASK-004 orchestration remains unchanged.
- **AC-605:** TASK-005 strict `FAIL` and ROROLEE `PASS_WITH_CONTRACT_GAP` are both recorded.
- **AC-606:** AL-001 is documented without claiming resolution.
- **AC-607:** all seven `DeviceAction` values are mapped explicitly.
- **AC-608:** no new Domain action, field, enum, or wrapper is introduced.
- **AC-609:** the existing `DeviceTransport` is preserved.
- **AC-610:** an Application `DeviceAction` is not treated as a BLE/wire protocol.
- **AC-611:** the official programmable Application-to-ROROLEE downlink is investigated.
- **AC-612:** the manual ROROLEE I/O Console is not production `DeviceTransport` evidence.
- **AC-613:** Generic I/O directionality remains honest.
- **AC-614:** `AGENT_EVT_CUSTOM` is not misused as Application-to-device downlink.
- **AC-615:** every Wonder Quest business-capable Generic I/O endpoint requires explicit `AGENT_AUD_USER`.
- **AC-616:** default `AGENT_AUD_AI` is forbidden for business/hardware execution endpoints.
- **AC-617:** no direct LLM-to-MCP/tool-to-hardware authority path is permitted.
- **AC-618:** synthetic `screen0`/`led0` audience behavior is documented honestly.
- **AC-619:** the tested USER pre-registration result is recorded as blocked; duplicate endpoint behavior is not treated as safe override semantics.
- **AC-620:** SHOW candidate mappings document possible semantic collapse.
- **AC-621:** the `PLAY_TTS` text-versus-PCM mismatch is recorded with no fake mapping.
- **AC-622:** the `LED_STATE`-versus-RGB mismatch is recorded with no fake mapping.
- **AC-623:** `WORLD_REFRESH` execution ownership remains `UNDECIDED / DEFERRED`.
- **AC-624:** SCREEN and LED runtime Gates are separate.
- **AC-625:** the SCREEN Gate may rely on accepted LCD bring-up.
- **AC-626:** LED capability is not declared before independent hardware proof.
- **AC-627:** no fixed delay, log parsing, probe, ready-callback override, or retry-until-success is used.
- **AC-628:** no mandatory connect-time unsolicited behavior is designed.
- **AC-629:** no inbound Port is created.
- **AC-630:** raw agent_link/BLE frames do not enter Domain/Application.
- **AC-631:** no production adapter file is created.
- **AC-632:** the agent_link SDK is not patched.
- **AC-633:** no Agent Stack, TiDB, MOSS, Cloud Vision, or Camera upload work is introduced.
- **AC-634:** evidence labels distinguish `OFFICIAL DOCUMENTED`, `SOURCE VERIFIED`, `RUNTIME VERIFIED`, `UNVERIFIED`, `ARCHITECTURAL INFERENCE`, and `DEFERRED`.
- **AC-635:** an unavailable/unverified downlink produces `BLOCKED_BY_ROROLEE_APPLICATION_DOWNLINK_CONTRACT`.
- **AC-636:** an Agent-Stack-only downlink is reported as a dependency; Agent Stack is not implemented in TASK-006.
- **AC-637:** TASK-006 completion is a credible contract/capability verdict, not an adapter.
- **AC-638:** no TASK-007 work begins.

## Explicitly out of scope

- production `DeviceTransport` adapter;
- Agent Stack runtime integration, HTTP, auth, or NDJSON;
- TiDB, MOSS, Cloud Vision, or Camera upload;
- full FIND_GREEN real runtime;
- audio/TTS implementation;
- composite production firmware;
- inbound Application event contract;
- retry, offline queue, or idempotency system;
- World projection/cache design;
- Safety expansion;
- agent_link SDK patch;
- arbitrary GPIO control;
- TASK-007 and later work.

## Stop declaration

Stop after recording and validating the SCREEN Gate and AL-002 governance
conclusions. Do not commit, tag, attempt another runtime workaround, connect
ROROLEE, implement a production adapter, begin the LED Gate, or begin TASK-007.
Await Owner review.
