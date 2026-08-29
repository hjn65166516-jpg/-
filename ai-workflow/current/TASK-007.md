# TASK-007 — Fast Demo Vertical Slice

- **Status:** IN PROGRESS — PHASE 2A ACCEPTED
- **Owner decision:** `DEC-015 — Fast Demo Architecture Waiver`
- **Task class:** one-slice DEV/DEMO integration
- **Quest scope:** `FIND_GREEN` only
- **Reward scope:** `ADD_TREE` only
- **Transport:** ESP32-S3 ↔ USB Serial / JSONL ↔ PC Bridge ↔ HTTPS ↔ TiDB Agent Stack
- **ROROLEE dependency:** NONE; TASK-006 is not a blocker
- **Stop line:** only Phase 2A is accepted; TASK-007 is not fully accepted or complete

## Implementation status

TASK-007 is **IN PROGRESS**. Only TASK-007 Phase 2A is accepted. The complete
TASK-007 Fast Demo success loop is not yet accepted or complete.

Completed and accepted through Phase 2A:

1. **Phase 1 — Fast Demo command and presentation foundation**
   - versioned Fast Demo JSONL protocol;
   - `START_FIND_GREEN`, `ACK`, and `QUEST_STARTED`;
   - idempotent `request_id` handling;
   - LCD `FIND GREEN` presentation;
   - basic PC Bridge serial path.
2. **GPIO1 physical button**
   - momentary button wired from GPIO1 to GND;
   - `INPUT_PULLUP`, active-low input;
   - debounce, release, and re-arm behavior implemented;
   - held input does not trigger repeatedly;
   - runtime verified.
3. **Phase 2A — Camera capture**
   - GC2145 initialization verified;
   - 240x240 RGB565 frames with `len=115200`;
   - while `FIND_GREEN` is active, the accepted path is
     `BUTTON_PRESSED` → `CAPTURE_START` → `CAPTURE_OK`;
   - an inactive quest does not allow a button press to trigger capture;
   - a held button does not repeat capture;
   - 10 consecutive manual captures passed;
   - no watchdog, reset, or serial-corruption failure was observed;
   - acceptance passed using one persistent COM session.

Phase 2A accepted checkpoint:

- commit: `200b489906d09b12e7c464b1879aa6ad6505e02b`;
- tag: `wonder-quest-task-007-phase2a-accepted`.

## Next phase

**Phase 2B — Local Deterministic FIND_GREEN Verifier**

```text
FIND_GREEN active
→ GPIO1 press
→ GC2145 frame
→ local deterministic green verifier
→ SUCCESS / FAIL / UNCERTAIN
```

Phase 2B does not yet integrate TASK-004 authoritative success handling,
`ADD_TREE`, World Growth UI, TiDB Agent Stack, or personality feedback.

## Remaining TASK-007 work

- local deterministic green verifier;
- `VERIFY_SUCCESS` / `VERIFY_FAIL` / `VERIFY_UNCERTAIN`;
- TASK-004 authoritative success integration;
- `ADD_TREE`;
- World Growth integration;
- TiDB Agent Stack personality feedback;
- the complete Fast Demo success loop.

## Runtime acceptance discipline

Acceptance testing must use one persistent serial connection. Repeatedly
opening, closing, and reopening ESP32 USB Serial/JTAG can cause:

```text
USB_UART_CHIP_RESET
→ ESP32 reboot
→ quest state loss
→ counters reset
→ false regression
```

Do not repeatedly reopen the COM port within one runtime acceptance flow. Do
not run `esptool` or `read_mac` during an active acceptance session.

## Goal

Deliver one demonstrable, end-to-end `FIND_GREEN` loop while preserving
deterministic authority and the accepted Domain/Application boundaries:

```text
PC Bridge
→ START_FIND_GREEN
→ ESP32 LCD displays the quest
→ ESP32 Camera captures transient input
→ local deterministic green verifier
→ VERIFY_SUCCESS
→ Wonder Quest Application/Domain applies ADD_TREE
→ TiDB Agent Stack generates personality feedback
→ PC Bridge validates the feedback
→ ESP32 LCD displays success
```

`START_FIND_GREEN` is a task-scoped JSONL Demo protocol command. It is not a new
Domain `DeviceAction`, Domain event, reward, or production wire contract.
`VERIFY_SUCCESS` and `WORLD_UPDATED` with `ADD_TREE` retain their accepted
Domain/Application meanings; the transport must not invent or reinterpret them.

## Approved architecture

```text
TiDB Agent Stack
  personality feedback; no state/reward/device authority
        ↕ HTTPS
PC Bridge — DEV/DEMO connector
  deterministic orchestration / ActionGuard / JSONL protocol translation /
  Agent-output validation
        ↕ USB Serial / JSONL
ESP32-S3
  LCD / Camera / local deterministic green verifier / local execution /
  final device-side validation

Wonder Quest Domain/Application remains authoritative for game state,
verification-to-event mapping, reward issuance, and World updates.
```

The PC Bridge is explicitly replaceable and DEV/DEMO-only. This task does not
select the final production connector or production deployment topology.

## Fixed scope

- exactly one quest: `FIND_GREEN`;
- exactly one reward on deterministic success: `ADD_TREE`;
- one ESP32-S3 connected to one PC Bridge over USB Serial;
- a versioned, closed JSONL message allowlist for the minimum task flow;
- ESP32 LCD quest and success presentation;
- ESP32 Camera input processed transiently;
- local deterministic green verification;
- accepted Application/Domain success and World-update ordering;
- one TiDB Agent Stack personality-feedback request after authoritative success;
- deterministic PC Bridge validation before any Agent text is sent to the device;
- deterministic device-side validation before LCD execution;
- a safe local fallback success message if Agent Stack is unavailable, late,
  malformed, or rejected.

## Explicitly out of scope

- any quest other than `FIND_GREEN` or reward other than `ADD_TREE`;
- Cloud Vision or any first-version dependency on cloud image analysis;
- ROROLEE, agent_link, BLE, `screen0`, Generic I/O `0x33`, or TASK-006 closure;
- medical, diagnostic, therapeutic, treatment, rehabilitation, or health claims;
- persistent storage of raw child images or video;
- direct upload of raw Camera media to Agent Stack, TiDB, logs, analytics,
  backups, model training, or any other persistent/cloud system;
- LLM authority over verification, rewards, game state, World state, protocol
  commands, target device selection, or hardware execution;
- production `DeviceTransport`, production security claims, broad connector
  abstraction, multi-device routing, offline queues, or generalized quests;
- expansion beyond the separately approved TASK-007 implementation phase.

## Authority and safety boundaries

### Wonder Quest Domain/Application

Domain/Application is the only authority that may map an accepted deterministic
verification result to `VERIFY_SUCCESS`, issue `ADD_TREE`, and record the World
update. Preserve the accepted success order from TASK-004:

```text
local deterministic verifier result
→ append VERIFY_SUCCESS
→ append WORLD_UPDATED with ADD_TREE
→ request non-authoritative personality feedback
→ present validated success output
```

An Agent Stack timeout or rejected response must not roll back, duplicate, or
change an already-authorized reward. Repeated or stale serial input must not
issue a second reward for the same Demo execution.

### PC Bridge

The PC Bridge owns deterministic orchestration, `ActionGuard`, protocol
translation, correlation, and Agent-output validation. It must:

- accept only the closed, versioned JSONL message types defined for this slice;
- validate schema, types, sizes, current state, quest identity, correlation ID,
  ordering, and duplicate/stale messages;
- fail closed on malformed or out-of-order input;
- never derive a reward or authoritative success solely from Agent output;
- constrain Agent personality feedback to display-only text with an explicit
  length/character policy and a safe local fallback;
- keep credentials and HTTPS concerns on the PC side, never in firmware;
- avoid logging raw Camera media or secrets.

### ESP32-S3

ESP32-S3 owns sensing, local hardware execution, local deterministic green
verification, and final device-side validation. It must:

- display only allowlisted, validated task/success presentation commands;
- reject unknown, malformed, oversized, stale, or state-incompatible commands;
- capture/process Camera input transiently and emit only minimum derived
  evidence needed by the Application flow;
- never treat personality text as a device command;
- never execute a reward, state mutation, or arbitrary hardware operation from
  LLM text.

### TiDB Agent Stack

TiDB Agent Stack remains the cloud Agent/AI runtime. In this slice it may
generate personality feedback from minimum non-media context after authoritative
success. Its output is untrusted presentation content. It cannot verify green,
issue `ADD_TREE`, mutate authoritative state, select arbitrary JSONL commands,
or directly control LCD, Camera, GPIO, audio, or any other hardware.

## Privacy boundary

Raw child images/video must not be persisted. The first version performs local
deterministic verification and sends only minimum derived evidence and approved
non-media context across the PC/Agent boundary. Temporary buffers must have a
defined lifetime and deletion/reset behavior before implementation approval.

## Remaining demo failure behavior to define

- Agent Stack timeout/unavailability → use the fixed safe local success copy;
- invalid Agent output → reject it and use the fixed safe local success copy;
- serial disconnect or malformed/out-of-order JSONL → fail closed, show a safe
  recoverable state, and do not duplicate reward issuance;
- verifier non-success → no `VERIFY_SUCCESS`, no `ADD_TREE`, and no success
  personality request;
- failure after authoritative reward persistence → report degraded presentation
  without retrying or duplicating the reward.

Exact timeout values, payload-size limits, retry policy, correlation format,
fallback copy, and transient-buffer lifetime remain prerequisites for the
affected later phases, not facts established by the Phase 2A acceptance.

## Acceptance criteria

These criteria describe acceptance of the complete TASK-007 slice. The Phase 2A
checkpoint does not establish that the complete set has passed.

- **AC-701:** the only quest executed is `FIND_GREEN`.
- **AC-702:** the only success reward is one `ADD_TREE` per Demo execution.
- **AC-703:** the path is ESP32-S3 ↔ USB Serial / JSONL ↔ PC Bridge ↔ HTTPS ↔ TiDB Agent Stack.
- **AC-704:** `START_FIND_GREEN` is Demo protocol only and does not expand Domain contracts.
- **AC-705:** LCD quest presentation occurs before Camera verification.
- **AC-706:** green verification is local and deterministic; Cloud Vision is not required.
- **AC-707:** only deterministic Application/Domain logic can emit `VERIFY_SUCCESS` and authorize `ADD_TREE`.
- **AC-708:** TiDB Agent Stack is called only for non-authoritative personality feedback after success authority is established.
- **AC-709:** PC Bridge validates Agent output before forwarding display content.
- **AC-710:** ESP32 performs final device-side validation before LCD execution.
- **AC-711:** no LLM output directly mutates reward/state or executes hardware.
- **AC-712:** ROROLEE, agent_link, BLE, `screen0`, and `0x33` are absent from the runtime dependency graph.
- **AC-713:** raw child media is neither persisted nor uploaded to cloud services.
- **AC-714:** no medical or treatment claim is introduced.
- **AC-715:** Agent failure has a deterministic safe local fallback and cannot duplicate or revoke an authorized reward.
- **AC-716:** malformed, stale, duplicate, oversized, or out-of-order JSONL fails closed.
- **AC-717:** accepted TASK-002 through TASK-006 evidence and protected firmware remain unchanged except for the TASK-006 pause/governance update.
- **AC-718:** implementation evidence distinguishes local verification, Domain/Application authority, Agent feedback generation, Bridge validation, serial delivery, and final LCD execution.

## Remaining implementation boundaries

The remaining implementation plan must identify only the minimum task-scoped
files and tests for:

1. the versioned JSONL contract and PC Bridge state transitions;
2. deterministic `ActionGuard` and Agent-text validation;
3. ESP32 command/evidence validation plus LCD/Camera/local verifier integration;
4. the existing Application/Domain `VERIFY_SUCCESS` → `ADD_TREE` path;
5. TiDB Agent Stack session/turn integration derived from the official contract;
6. timeout/fallback, duplicate, ordering, privacy, and negative-path evidence.

Any work beyond the accepted Phase 2A checkpoint requires its applicable scope
and approval. Phase 2A acceptance must not be represented as acceptance of the
complete TASK-007 slice.
