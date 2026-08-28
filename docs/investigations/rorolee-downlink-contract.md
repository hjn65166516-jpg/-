# ROROLEE Application Downlink Contract Investigation

- **Investigation:** TASK-006 Layer-2 Gate
- **Date:** 2026-08-28
- **Status:** COMPLETE FOR CURRENT EVIDENCE; official programmable downlink remains unverified
- **Current verdict:** `BLOCKED_BY_ROROLEE_APPLICATION_DOWNLINK_CONTRACT`
- **Production adapter authorized:** NO

## Question

Does an official programmable path exist by which Wonder Quest Application logic
can select a bound ROROLEE/device context and deliver an accepted `DeviceAction`
through ROROLEE and agent_link, without inventing an API or relying on direct LLM
hardware authority?

This investigation addresses Layer 2 only. It does not dispute the runtime-proven
Layer-3 BLE/agent_link path.

## Evidence sources audited

| Source | What it can establish | Classification |
|---|---|---|
| Architecture V1.3, commit `97c482a` | Target three-layer architecture and Adapter boundary | **OFFICIAL DOCUMENTED** project governance |
| TASK-005 accepted runtime proof, commit `2a0e21a` | Official ROROLEE discovery, binding, manual Generic I/O command and custom event behavior | **RUNTIME VERIFIED** |
| Audited 17-file agent_link snapshot | Generic I/O direction, `0x33` dispatch, manifest, audience, callbacks, FFC4 event behavior | **SOURCE VERIFIED** |
| Official ROROLEE UI observed during TASK-005 | Manual I/O Console behavior only | **RUNTIME VERIFIED**, not a programmable API contract |
| Public official-source discovery performed on 2026-08-28 | No applicable official ROROLEE Application/Connector downlink API contract was located | Contract remains **UNVERIFIED**; absence is not proof of non-existence |

No unofficial search result, generic BLE utility, private endpoint inference, or
manual UI behavior is promoted to an official programmable contract.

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

## Missing Layer-2 contract

| Required question | Current answer | Evidence status |
|---|---|---|
| Is there a PC/Application-callable interface? | No applicable official interface has been verified | **UNVERIFIED** |
| Is the path an Agent Stack tool? | Not established | **UNVERIFIED** |
| Is it a Connector API? | Not established | **UNVERIFIED** |
| Is it a Custom Service path? | Not established | **UNVERIFIED** |
| Is it cloud-only or ROROLEE-local? | Manual UI is local/officially observed; programmable topology is unknown | **UNVERIFIED** |
| Is the manual I/O Console the only exposed path? | It is the only path observed so far, but exclusivity is not proven | **RUNTIME VERIFIED / UNVERIFIED** |
| How is a bound device selected? | No official callable contract found | **UNVERIFIED** |
| What identity/context names the target? | Device name supports discovery, but no programmable target identifier is verified | **UNVERIFIED** |
| What auth, permission, or product registration is required? | No callable contract found | **UNVERIFIED** |
| Can USER endpoints be invoked programmatically? | Manual UI invocation works; programmatic invocation is not verified | **RUNTIME VERIFIED / UNVERIFIED** |
| What method and schema are used? | Not verified | **UNVERIFIED** |
| What does success mean? | Not defined for Application callers | **UNVERIFIED** |
| What does ACK mean? | TASK-005 observed `status=0,error=0`; whether this means request accepted, App accepted, BLE write, or callback completion is undocumented for an Application API | **RUNTIME VERIFIED observation / contract UNVERIFIED** |
| What errors exist? | Not verified | **UNVERIFIED** |
| What happens on disconnect or ambiguous delivery? | BLE lifecycle is known; Application delivery semantics are not | **RUNTIME VERIFIED / UNVERIFIED** |
| Is retry documented? | No applicable downlink contract found | **UNVERIFIED** |
| Is idempotency documented? | No applicable downlink contract found | **UNVERIFIED** |
| What payload limits apply? | ATT MTU 256 was observed; end-to-end Application payload limits are not documented | **RUNTIME VERIFIED observation / UNVERIFIED** |
| Is fragmentation documented? | agent_link internal framing exists, but no Application downlink contract was found | **SOURCE VERIFIED / UNVERIFIED** |
| Does the path depend on Agent Stack? | Architecture suggests the official cloud chain, but the required callable downlink has not been verified | **ARCHITECTURAL INFERENCE / UNVERIFIED** |

## Directionality and non-equivalence rules

The verified paths are:

```text
official ROROLEE manual USER control
→ SDK-defined Generic I/O 0x33
→ ESP32 callback

ESP32 AGENT_EVT_CUSTOM
→ FFC4 after subscription
→ official ROROLEE observation
```

Neither proves:

```text
PC Application
→ official programmable ROROLEE API
→ selected bound device
```

`AGENT_EVT_CUSTOM` is device-to-App and must not be reinterpreted as
Application-to-device downlink. A manual ROROLEE I/O Console is test evidence for
Layer 3, not a production implementation of the Application `DeviceTransport`.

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

## Required evidence to reopen the Gate

An applicable official contract or runtime-accessible official interface must
establish:

1. the Application/Connector invocation surface;
2. bound-device selection and target identity;
3. authentication, authorization, product/registration prerequisites;
4. whether explicit USER endpoints are programmatically invocable;
5. request method/schema and business-semantic mapping;
6. success, ACK, error, timeout, disconnect, and ambiguous-delivery semantics;
7. payload/fragmentation limits;
8. retry and idempotency rules;
9. whether Agent Stack is mandatory.

If Agent Stack is mandatory, TASK-006 stops and reports the dependency. It must
not implement Agent Stack. If the contract remains unavailable or unverified, the
Gate result remains:

```text
BLOCKED_BY_ROROLEE_APPLICATION_DOWNLINK_CONTRACT
```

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
tested local directions. The missing item is the official programmable Layer-2
Application downlink contract. Therefore no production `DeviceTransport` adapter
can be designed honestly yet, and none is authorized by TASK-006.

The SCREEN capability path has an additional independent blocker, AL-002. It
prevents a canonical USER-only `screen0` from being established through the
tested public lifecycle. AL-001 also remains OPEN. Neither debt item changes the
verified transport-feasibility evidence or authorizes another runtime workaround.
