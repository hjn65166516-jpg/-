# ROROLEE Agent-Mediated Downlink and Execution Contract Investigation

- **Investigation:** TASK-006 Layer-2 Gate, re-reviewed against DEC-014
- **Date:** 2026-08-28
- **Status:** COMPLETE FOR CURRENT GOVERNANCE EVIDENCE; candidate platform loop is source-visible and runtime-unverified
- **Candidate baseline:** `f4908e58d02ea1a1137a905a1d34ea05d6620d66`
- **Primary verdict:** `BLOCKED_BY_AGENT_TO_DEVICE_EXECUTION_AUTHORITY_CONTRACT`
- **Legacy verdict scope:** `BLOCKED_BY_ROROLEE_APPLICATION_DOWNLINK_CONTRACT` applies only to a backend Application `DeviceTransport` mapping, not to platform-loop existence
- **SCREEN-specific verdict:** `BLOCKED_BY_USER_SCOPED_SCREEN_ENDPOINT_CONTRACT`
- **AL-001 / AL-002:** OPEN
- **Production adapter authorized:** NO

## Question

Does the DEC-014 candidate establish an official Device → prompt → Agent → device
path, and if so, does that path also establish a Wonder Quest-safe authorization
and final execution contract or a production backend `DeviceTransport` mapping?

This investigation separates platform-loop existence from project runtime proof,
safe execution authority, and the backend Application boundary. It does not
dispute the TASK-005 runtime-proven Layer-3 BLE/agent_link path.

## Evidence sources audited

| Source | What it can establish | Classification |
|---|---|---|
| Architecture V1.3, commit `97c482a` | Target three-layer architecture and Adapter boundary | **OFFICIAL DOCUMENTED** project governance |
| TASK-005 accepted runtime proof, commit `2a0e21a` | Official ROROLEE discovery, binding, manual Generic I/O command and custom event behavior | **RUNTIME VERIFIED** |
| Audited 17-file agent_link snapshot | Generic I/O direction, `0x33` dispatch, manifest, audience, callbacks, FFC4 event behavior | **SOURCE VERIFIED** |
| Official ROROLEE UI observed during TASK-005 | Manual I/O Console behavior only | **RUNTIME VERIFIED**, not a programmable API contract |
| Public official-source discovery performed on 2026-08-28 | No applicable official ROROLEE Application/Connector downlink API contract was located | Contract remains **UNVERIFIED**; absence is not proof of non-existence |
| DEC-014 candidate commit `f4908e58d02ea1a1137a905a1d34ea05d6620d66` | Adds `AGENT_EVT_PROMPT`, `agent_link_push_prompt()`, and an example expecting Agent → `camera0` MCP/Generic-I/O execution | **SOURCE VERIFIED** candidate behavior; **RUNTIME UNVERIFIED** |

No unofficial search result, generic BLE utility, private endpoint inference, or
manual UI behavior is promoted to an official programmable contract. Candidate
source comments about App forwarding are not promoted to project runtime proof.

## What is already verified

### Layer 3 transport

- ROROLEE discovers and binds the Wonder Quest device: **RUNTIME VERIFIED**.
- BLE connection and reconnect advertising behavior: **RUNTIME VERIFIED**.
- `caps=0` and a USER-scoped test endpoint are accepted: **RUNTIME VERIFIED**.
- ROROLEE parses the Generic I/O manifest: **RUNTIME VERIFIED**.
- Generic I/O OUT means Agent/App → device in the public SDK header:
  **SOURCE VERIFIED**.
- Generic I/O actuator dispatch uses SDK command `0x33`: **SOURCE VERIFIED** and
  manually **RUNTIME VERIFIED** through official ROROLEE.
- ESP32 → ROROLEE `AGENT_EVT_CUSTOM` / FFC4 after subscription:
  **RUNTIME VERIFIED**.
- ATT MTU 256 was observed in one accepted run: **RUNTIME VERIFIED observation**,
  not a fixed protocol constant.

### Authority metadata

The source defines:

- `AGENT_AUD_AI = 0`: default, LLM-callable/MCP-visible;
- `AGENT_AUD_USER = 1`: user/App only, hidden from the LLM.

Wonder Quest business/hardware endpoints require explicit `AGENT_AUD_USER`.
This is a project P0 authority decision applied at the integration/manifest layer,
not a new Domain field.

### Synthetic endpoint caveat

The SDK's synthetic `screen0` and `led0` descriptor initializers omit `audience`,
so zero-initialization makes them `AGENT_AUD_AI`. They are not directly acceptable
for Wonder Quest business mapping.

The isolated TASK-006 SCREEN Gate tested explicit USER registration after
`agent_link_init()` and before `agent_link_start()`. This public lifecycle did
not suppress or replace the synthetic endpoint:

```text
register_io[0]: screen0    synthetic; default AGENT_AUD_AI
register_io[1]: screen0    application; explicit AGENT_AUD_USER
start: io=2
```

The source establishes that synthetic registration occurs inside
`agent_link_init()` and that `agent_link_register_io()` appends descriptors
without rejecting or replacing duplicate IDs. These facts are **SOURCE VERIFIED**
and **RUNTIME VERIFIED**.

The manifest was deliberately not exposed to ROROLEE because duplicate endpoint
identity violated the Gate's fail-closed authority rule. ROROLEE connection,
manifest acceptance, USER control, callback, and test-text rendering are
**NOT TESTED**, not failures.

The SCREEN Gate result is:

```text
BLOCKED_BY_USER_SCOPED_SCREEN_ENDPOINT_CONTRACT
```

This is tracked as `AL-002 — agent_link synthetic endpoint authority/override
contract gap`. It is not a BLE transport, LCD, ROROLEE runtime, or Generic I/O
failure.

### SCREEN Gate evidence

| Evidence | Result | Classification |
|---|---|---|
| isolated firmware build/flash | PASS | **RUNTIME VERIFIED** |
| declared capability | `AGENT_CAP_SCREEN` only; runtime `caps=0x0004` | **RUNTIME VERIFIED** |
| accepted LCD initialization | PASS | **RUNTIME VERIFIED** |
| audited SDK integrity | 17 files, byte-identical to TASK-005 snapshot | **SOURCE VERIFIED** |
| duplicate `screen0` registration | two entries; start reports `io=2` | **RUNTIME VERIFIED** |
| official ROROLEE connection | deliberately not attempted | **NOT TESTED** |
| manifest and USER control | deliberately not attempted | **NOT TESTED** |
| `SCREEN_GATE_OK` send/callback/render | zero sends; not exercised | **NOT TESTED** |
| retry | zero | **RUNTIME VERIFIED** |

AL-002 requires an official/public mechanism that preserves one unique
USER-only screen endpoint and deterministic manifest identity. Endpoint renaming,
capability-semantic workarounds, accepting AI authority, or a local SDK patch are
not approved closures.

## What `f4908e58` changes

The exact candidate commit changes seven files. For the governed path it:

1. adds `AGENT_EVT_PROMPT = 4`;
2. adds `agent_link_push_prompt(const char *utf8)`;
3. frames the text as one FFC4 control-plane event after the transport's existing
   `is_ready` check;
4. documents `ESP_OK` as queued-for-send, rejects an oversized single frame, and
   states that a dropped frame is not resent;
5. states that the App forwards firmware-authored text verbatim to the Agent;
6. changes the upstream camera example to push a fixed prompt every ten seconds
   and expect the Agent to call `camera0`, returning through `0x33 IoActuate` to
   the camera callback.

This is sufficient to replace the former broad inference that no official
Agent-mediated platform loop exists. It is not sufficient to accept the loop for
Wonder Quest:

- no candidate build, flash, ROROLEE connection, prompt forwarding, Agent call,
  command callback, or hardware result is runtime-verified in this project;
- the example's `camera0` descriptor omits `audience`, leaving it at default
  `AGENT_AUD_AI`; the Agent therefore calls an AI-visible hardware endpoint;
- the candidate does not define a closed Wonder Quest `DeviceAction` command
  envelope, user/device binding, deterministic allowlist and argument validation,
  or final execution receipt;
- queued-for-send is not App acceptance, Agent completion, `0x33` delivery,
  callback completion, or hardware completion;
- the new API uses the existing readiness surface and does not close AL-001;
- the commit does not change synthetic `screen0` registration/audience behavior
  and therefore does not close AL-002.

The upstream example is useful feasibility evidence and an unsafe production
authority model for this project. Both statements can be true at the same time.

## Re-scoped Layer-2 and execution contract

| Required question | Current answer | Evidence status |
|---|---|---|
| Does an official Agent-mediated platform path exist? | Yes at candidate-source level: prompt event → App forwarding → Agent → endpoint/`0x33` | **SOURCE VERIFIED / RUNTIME UNVERIFIED** |
| Is there a PC/backend Application-callable interface? | No applicable official interface has been verified | **UNVERIFIED** |
| Is the prompt path a production `DeviceTransport` mapping? | No; it originates in firmware and is directionally/semantically different | **NOT ESTABLISHED** |
| Is the path an Agent Stack tool or Connector API? | The source example names an Agent/MCP endpoint, but the callable cloud/Application contract is not defined here | **SOURCE VERIFIED example / contract UNVERIFIED** |
| Is it cloud-only or ROROLEE-local? | App forwarding is stated; deploy/runtime topology remains unverified | **SOURCE VERIFIED statement / RUNTIME UNVERIFIED** |
| Is the manual I/O Console the only exposed path? | It is the only path observed so far, but exclusivity is not proven | **RUNTIME VERIFIED / UNVERIFIED** |
| How is a bound device selected? | No official callable contract found | **UNVERIFIED** |
| What identity/context names the target? | Device name supports discovery, but no programmable target identifier is verified | **UNVERIFIED** |
| What auth, permission, or product registration is required? | No callable contract found | **UNVERIFIED** |
| Can USER endpoints be invoked by the Agent? | The example uses an AI-visible endpoint, not a USER-only endpoint | **SOURCE VERIFIED example; safe USER path UNVERIFIED** |
| What method and schema are used? | Prompt is UTF-8 event `0x04`; final Wonder Quest command schema is not defined | **SOURCE VERIFIED / UNVERIFIED** |
| What does prompt-send success mean? | Queued for send only | **SOURCE VERIFIED** |
| What does ACK mean? | TASK-005 observed `status=0,error=0`; whether this means request accepted, App accepted, BLE write, or callback completion is undocumented for an Application API | **RUNTIME VERIFIED observation / contract UNVERIFIED** |
| What errors exist? | Not verified | **UNVERIFIED** |
| What happens on disconnect or ambiguous delivery? | BLE lifecycle is known; Application delivery semantics are not | **RUNTIME VERIFIED / UNVERIFIED** |
| Is retry documented? | No applicable downlink contract found | **UNVERIFIED** |
| Is idempotency documented? | No applicable downlink contract found | **UNVERIFIED** |
| What payload limits apply? | ATT MTU 256 was observed; end-to-end Application payload limits are not documented | **RUNTIME VERIFIED observation / UNVERIFIED** |
| Is fragmentation documented? | agent_link internal framing exists, but no Application downlink contract was found | **SOURCE VERIFIED / UNVERIFIED** |
| Does the path depend on Agent Stack? | It depends on an Agent-mediated App path; exact Agent Stack deployment/API contract is not established by this source commit | **SOURCE VERIFIED / UNVERIFIED** |

## Directionality and non-equivalence rules

The runtime-verified paths remain:

```text
official ROROLEE manual USER control
→ SDK-defined Generic I/O 0x33
→ ESP32 callback

ESP32 AGENT_EVT_CUSTOM
→ FFC4 after subscription
→ official ROROLEE observation
```

The candidate additionally defines, at source level only:

```text
ESP32 firmware-authored prompt
→ AGENT_EVT_PROMPT / FFC4
→ App forwards text verbatim
→ Agent calls AI-visible camera0
→ Generic I/O 0x33
→ ESP32 callback
```

That candidate path does not prove runtime completion, safe authority, or:

```text
PC Application
→ official programmable ROROLEE API
→ selected bound device
```

`AGENT_EVT_CUSTOM` is device-to-App and must not be reinterpreted as
Application-to-device downlink. A manual ROROLEE I/O Console is test evidence for
Layer 3, not a production implementation of the Application `DeviceTransport`.
Likewise, `agent_link_push_prompt()` is a firmware-originated Agent input, not a
backend `DeviceTransport.send_action()` implementation.

## Semantic mapping rule

An official wire/API contract does not need to preserve Domain JSON
byte-for-byte. A legal mapping must instead be deterministic, unambiguous, retain
business-relevant meaning and required correlation, and state exactly where each
field terminates.

For example:

```text
SHOW_SUCCESS(action_id=A, text=T)
→ screen0(value=T)
```

may eventually be acceptable if the firmware no longer needs the subtype,
correlation is satisfied at another governed layer, and the Owner explicitly
approves the reduction. It is not automatically lossless.

The same reasoning does not currently close:

- `PLAY_TTS{text}` → PCM audio callback;
- `LED_STATE{semantic state}` → RGB;
- `WORLD_REFRESH{}` → an undecided execution owner.

## Required evidence to reopen the candidate Gate

Before the candidate can move beyond governance review, a separately approved
Gate must establish:

1. exact-candidate provenance without modifying the TASK-005 frozen snapshot;
2. real Device → prompt → App → Agent → command → Device completion;
3. bound-user, Agent/session, and device target identity;
4. an approved alternative to direct AI/LLM authority over hardware endpoints;
5. a closed command/`DeviceAction` mapping and deterministic firmware allowlist,
   schema, range, state, and replay validation;
6. success, ACK, error, timeout, disconnect, and ambiguous-delivery semantics at
   every boundary, including final execution receipt if required;
7. payload/fragmentation limits, retry, and idempotency rules;
8. whether and how USER-only endpoints are callable without reopening AL-002;
9. whether Agent Stack is mandatory and, separately, whether any backend
   Application `DeviceTransport` mapping is required.

If Agent Stack is mandatory, TASK-006 stops and reports the dependency. It must
not implement Agent Stack. Until the safe final execution contract and runtime
proof exist, the candidate Gate result remains:

```text
BLOCKED_BY_AGENT_TO_DEVICE_EXECUTION_AUTHORITY_CONTRACT
```

For a separately proposed backend Application `DeviceTransport`, the narrower
`BLOCKED_BY_ROROLEE_APPLICATION_DOWNLINK_CONTRACT` remains applicable until an
official caller/target/mapping contract is verified.

## Inbound contract gap

The opposite direction is also incomplete:

```text
ESP32 → FFC4 / AGENT_EVT_CUSTOM → ROROLEE    RUNTIME VERIFIED
ROROLEE → Application                         UNVERIFIED
```

This investigation does not create an inbound Port, callback, Domain union, or
raw wire envelope. Any future need for inbound Application semantics requires a
separate Owner-approved contract task.

## Conclusion

The official ROROLEE/agent_link transport is feasible and runtime-proven for the
TASK-005 local directions. The DEC-014 candidate additionally establishes an
intended official Agent-mediated loop at source level, so absence of a platform
loop is no longer the main blocker. The candidate is not runtime-verified here,
and its example uses direct AI-visible hardware authority. The primary blocker is
therefore the safe Agent-to-device authorization and final execution contract,
not platform-loop existence.

Production `DeviceTransport` remains NOT APPROVED. The firmware-originated prompt
path is not equivalent to a backend Application downlink, and no production
adapter can be designed honestly from the candidate alone.

The SCREEN capability path has an additional independent blocker, AL-002. It
prevents a canonical USER-only `screen0` from being established through the
tested public lifecycle, but it is not the global platform-loop blocker. AL-001
also remains OPEN and is not closed by the candidate's existing readiness check.
Neither debt item authorizes another runtime workaround.

The TASK-005 runtime proof at commit `2a0e21a` / tag
`wonder-quest-task-005-runtime-proof` remains frozen and is not rewritten or
relabeled as evidence for `f4908e58`.
