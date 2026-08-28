# TASK-006 — DeviceAction → ROROLEE Capability & Downlink Contract Gate

- **Status:** PAUSED — INVESTIGATION CHECKPOINTED
- **Task class:** governance / capability / contract investigation
- **Owner approval:** governance artifacts plus the concluded SCREEN-only Runtime Gate; no production adapter
- **Architecture baseline:** commit `97c482a`, tag `wonder-quest-v1.3-architecture`
- **Domain baseline:** commit `b7ab567`, tag `wonder-quest-task-002-accepted`
- **Application Ports baseline:** commit `b94e4a3`, tag `wonder-quest-task-003-accepted`
- **TASK-004 baseline:** commit `9d02353`, tag `wonder-quest-task-004-accepted`
- **TASK-005 runtime-proof baseline:** commit `2a0e21a`, tag `wonder-quest-task-005-runtime-proof`
- **agent_link upstream candidate:** `f4908e58d02ea1a1137a905a1d34ea05d6620d66` under DEC-014; candidate only, not the TASK-005 runtime baseline
- **TASK-005 strict result:** `FAIL — AGENT_LINK_NOTIFY_READINESS_CONTRACT_GAP`
- **ROROLEE feasibility result:** `PASS_WITH_CONTRACT_GAP`
- **Platform-loop candidate:** Device → prompt → App → Agent → Generic I/O/MCP → device is **SOURCE VERIFIED / RUNTIME UNVERIFIED** at `f4908e58`
- **Primary governance blocker:** `BLOCKED_BY_AGENT_TO_DEVICE_EXECUTION_AUTHORITY_CONTRACT`
- **Legacy Layer-2 verdict:** `BLOCKED_BY_ROROLEE_APPLICATION_DOWNLINK_CONTRACT` is retained only for a backend Application `DeviceTransport` mapping; it is superseded as a claim that no official Agent-mediated platform loop exists
- **SCREEN Runtime Gate verdict:** `BLOCKED_BY_USER_SCOPED_SCREEN_ENDPOINT_CONTRACT`
- **Open technical debt:** `AL-001`, `AL-002`
- **Production DeviceTransport:** NOT APPROVED
- **Fast Demo disposition:** NOT A BLOCKER under `DEC-015`
- **Checkpointed prompt-path evidence:** Device → ROROLEE Prompt semantic path **RUNTIME VERIFIED**; Agent delivery/routing **UNVERIFIED**

## Purpose

Determine, with explicit evidence discipline, whether the accepted Application
`DeviceTransport` semantics can eventually map onto an official ROROLEE /
agent_link downlink without inventing an architecture, authority path, API, or
wire protocol.

TASK-006 completes when a credible mapping, capability, and contract verdict
exists. It does not implement a production `DeviceTransport` adapter.

## Pause disposition

This investigation is paused under `DEC-015 — Fast Demo Architecture Waiver`.
The pause checkpoints the evidence; it does not relabel unresolved contracts as
resolved, withdraw the findings, or approve a production ROROLEE transport.

The evidence boundary at pause is:

```text
Device → ROROLEE Prompt semantic path    RUNTIME VERIFIED
Agent delivery / routing                 UNVERIFIED
Agent → device execution authority       UNVERIFIED / BLOCKED FOR PRODUCTION
AL-001                                   OPEN
AL-002                                   OPEN
Production DeviceTransport               NOT APPROVED
```

These findings do not block `TASK-007`. The Fast Demo uses USB Serial / JSONL
and a DEV/DEMO PC Bridge instead of ROROLEE, `screen0`, or Generic I/O `0x33`.
Any future restart of TASK-006 requires a separate Owner decision and must
resume from this checkpoint rather than reinterpreting prior evidence.

## DEC-014 governance re-review

The exact upstream candidate `f4908e58d02ea1a1137a905a1d34ea05d6620d66`
adds `AGENT_EVT_PROMPT = 4` and `agent_link_push_prompt()`. The official source
states that the App forwards the firmware-authored text verbatim to the Agent.
Its camera example periodically pushes a prompt and expects the Agent to invoke
the AI-visible `camera0` endpoint, which returns through Generic I/O `0x33` to a
device callback. These facts establish an intended official Agent-mediated
platform loop at **SOURCE VERIFIED** level.

They do not establish project runtime acceptance. This repository has not
adopted, built, flashed, or exercised the candidate through ROROLEE, and the
candidate API returns success when a prompt is queued, documents no resend for a
dropped frame, and does not provide a device-execution receipt. The example's
`camera0` descriptor omits `audience`, so it remains default `AGENT_AUD_AI` and
is not an acceptable Wonder Quest hardware authority path.

Therefore the former broad inference — “no official programmable path, so the
platform loop is absent” — no longer governs this candidate. The unresolved
primary boundary is narrower and more important: which Agent output is allowed
to become which closed `DeviceAction`, how target identity and user authority
are bound, where deterministic schema/range/state validation occurs, and what
ACK/error/timeout/retry semantics mean before firmware execution. Until that
contract and a separately approved Runtime Gate pass:

```text
BLOCKED_BY_AGENT_TO_DEVICE_EXECUTION_AUTHORITY_CONTRACT
```

The exact label `BLOCKED_BY_ROROLEE_CONNECTOR_EXECUTION_CONTRACT` did not exist
in the checkpointed tracked documents. If used as shorthand for “no platform
loop exists,” it is superseded by the candidate source. If used for the still
missing secure Agent/Connector-to-device execution contract, its substance is
retained under the more precise blocker above.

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
| `SHOW_QUEST` | Present the current Quest text | USER-scoped Generic I/O `screen0`, STR through SDK-defined `0x33` | ESP32 LCD renderer | platform route **SOURCE VERIFIED / RUNTIME UNVERIFIED** at the candidate; unique USER endpoint **BLOCKED by AL-002**; safe business execution **UNVERIFIED** | Not implementable while execution authority and AL-002 remain open | Plain text may terminate subtype/action-id semantics; the governed reduction is undecided |
| `SHOW_VERIFYING` | Present deterministic verifying text | USER-scoped Generic I/O `screen0`, STR through SDK-defined `0x33` | ESP32 LCD renderer | same candidate route; unique USER endpoint **BLOCKED by AL-002**; safe business execution **UNVERIFIED** | Same execution-authority and AL-002 blocks | Same possible subtype/action-id reduction |
| `SHOW_SUCCESS` | Present deterministic success text | USER-scoped Generic I/O `screen0`, STR through SDK-defined `0x33` | ESP32 LCD renderer | same candidate route; unique USER endpoint **BLOCKED by AL-002**; safe business execution **UNVERIFIED** | Same execution-authority and AL-002 blocks | Same possible subtype/action-id reduction |
| `SHOW_HINT` | Present deterministic hint text | USER-scoped Generic I/O `screen0`, STR through SDK-defined `0x33` | ESP32 LCD renderer | same candidate route; unique USER endpoint **BLOCKED by AL-002**; safe business execution **UNVERIFIED** | Same execution-authority and AL-002 blocks | Same possible subtype/action-id reduction |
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
Layer 2 — Agent / Connector Execution Authority Contract
Official candidate route exists; deterministic authorization, semantic mapping,
target binding, delivery meaning, and final execution boundary remain unresolved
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

## Agent-mediated loop and Application downlink verdict

The accepted TASK-005 runtime evidence proves official ROROLEE manual control
through Generic I/O `0x33`. DEC-014 plus the exact `f4908e58` source now add a
different fact: firmware can queue an `AGENT_EVT_PROMPT`, the App is specified to
forward that text to the Agent, and the upstream example expects the Agent to
invoke an AI-visible actuator that returns to the device through `0x33`.

This means the broad platform-feasibility question is no longer blocked solely
by absence of an official programmable route. The candidate route is
**SOURCE VERIFIED / RUNTIME UNVERIFIED**. It still lacks a Wonder Quest-safe
execution contract: closed command schema, deterministic validation, user and
device binding, approved endpoint authority, ACK/error/timeout meaning, retry
and idempotency policy, and proof that the final firmware action completed.

The current primary verdict is therefore:

```text
BLOCKED_BY_AGENT_TO_DEVICE_EXECUTION_AUTHORITY_CONTRACT
```

The old `BLOCKED_BY_ROROLEE_APPLICATION_DOWNLINK_CONTRACT` remains applicable
only to a backend Application-driven `DeviceTransport`: a firmware-originated
prompt is not equivalent to a PC/backend caller selecting a bound device. No
official mapping from `DeviceTransport.send_action()` into the candidate route
has been verified, and inventing one remains prohibited.

The manual ROROLEE I/O Console and the source-only upstream example are neither
production `DeviceTransport` evidence nor runtime acceptance. Agent Stack must
not be implemented in TASK-006. Detailed evidence and open questions are in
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

The Owner-authorized SCREEN-only Runtime Gate has concluded. The DEC-014 review
does not authorize a dynamic-prompt Runtime Gate, further SCREEN workaround, LED
Gate, production adapter, or any other runtime work.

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

The candidate `agent_link_push_prompt()` checks the transport's existing
`is_ready` surface and returns once the frame is queued; it does not add a public
notification-readiness or delivery-receipt contract. The upstream camera example
uses a fixed periodic prompt, which is demo evidence, not an approved AL-001
closure or Wonder Quest lifecycle policy.

### AL-002

`AL-002 — agent_link synthetic endpoint authority/override contract gap` is OPEN
and specified in `docs/technical-debt/AL-002.md`.

It records that `AGENT_CAP_SCREEN` creates an SDK-owned synthetic `screen0` with
default AI audience, while the public registration API neither overrides it nor
rejects the duplicate explicit USER endpoint. No production screen mapping is
approved until an official public contract provides one unique USER-only
endpoint with deterministic manifest identity.

`f4908e58` does not modify this registration/audience behavior. AL-002 therefore
remains the blocker for the `screen0` capability mapping, but it is not the
global blocker for whether an Agent-mediated platform loop exists. Avoiding
`screen0` would avoid this specific Gate only; it would not close the primary
execution-authority contract.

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

## Audited source baselines

The TASK-005 vendored agent_link snapshot is read-only and remains the frozen
runtime-proof source:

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

The separate DEC-014 candidate is identified only by full SHA
`f4908e58d02ea1a1137a905a1d34ea05d6620d66`. Its commit changes seven files and
adds the prompt event/API plus an upstream camera example. Source review of that
commit does not rewrite the 17-file TASK-005 manifest and is not runtime evidence
for the candidate.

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

A production adapter proposal is allowed only after the Agent-mediated route is
runtime verified, its execution-authority contract is closed, required
capability Gates pass, a backend `DeviceTransport` mapping is separately
justified, and the Owner approves an implementation phase.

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
- **AC-611:** the `f4908e58` Agent-mediated prompt route is distinguished from a backend Application `DeviceTransport` downlink.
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
- **AC-635:** `BLOCKED_BY_ROROLEE_APPLICATION_DOWNLINK_CONTRACT` is not used as a global claim that the candidate platform loop is absent; it remains scoped to an unverified backend Application mapping.
- **AC-636:** an Agent-Stack-only downlink is reported as a dependency; Agent Stack is not implemented in TASK-006.
- **AC-637:** TASK-006 completion is a credible contract/capability verdict, not an adapter.
- **AC-638:** TASK-007 is not implemented within TASK-006; it may proceed independently only under DEC-015.
- **AC-639:** full SHA `f4908e58d02ea1a1137a905a1d34ea05d6620d66` identifies the candidate; component version `0.1.0` is not used as identity.
- **AC-640:** candidate source evidence is not promoted to ROROLEE/runtime evidence.
- **AC-641:** platform-loop existence is separated from safe authorization and final device execution.
- **AC-642:** the primary candidate blocker is `BLOCKED_BY_AGENT_TO_DEVICE_EXECUTION_AUTHORITY_CONTRACT`.
- **AC-643:** AL-001 and AL-002 remain OPEN without being misrepresented as global platform-loop blockers.
- **AC-644:** Production `DeviceTransport` remains NOT APPROVED.
- **AC-645:** the TASK-005 frozen runtime proof, vendored source, provenance, commit, and tag are not rewritten.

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
- TASK-007 implementation within this investigation, and all later work.

## Stop declaration

Stop after the DEC-014 governance re-review. Do not commit, tag, adopt or vendor
the candidate, build, flash, attempt a dynamic-prompt or SCREEN workaround,
connect/control ROROLEE, invoke an Agent or Generic I/O endpoint, implement a
production adapter, begin the LED Gate, or begin TASK-007. Await Owner review.
