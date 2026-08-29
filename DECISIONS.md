# Wonder Quest — Locked Project Decisions

> Status: ACTIVE / LOCKED
> Last updated: 2026-08-28
> Applies to: Codex, Codex CLI, DeepSeek, GLM-5.2, and all future contributors

## How to use this file

This file records the current project decisions that AI agents must not silently reinterpret, bypass, or overturn. When a task conflicts with this file, stop and report the conflict instead of implementing it.

A decision may be changed only through an explicit review led or approved by the human project owner. The change must record the reason, impact, risks, alternatives, and date in this file before implementation begins. Silence, model suggestions, temporary workarounds, and generated code do not count as approval.

## Locked decisions

### DEC-001 — Wonder Quest is not a medical product

Wonder Quest is positioned as an exploration, play, and learning experience. It must not diagnose, treat, monitor, predict, or claim to improve a disease or medical condition. Product copy, prompts, UI, data models, and demos must avoid medical claims and must not present the system as a substitute for professional care.

### DEC-002 — LLMs do not control the core state machine

The core state machine, transitions, rewards, permissions, completion rules, and safety boundaries are deterministic application code. An LLM may propose quest content, classifications, explanations, or replies, but it cannot directly mutate authoritative game state or bypass code-defined rules. All model output is untrusted input.

### DEC-003 — Every Quest must pass Schema and Safety validation

Every generated, imported, or edited Quest must pass both gates in this order before it can be issued:

1. Schema Validator: validates structure, required fields, types, enum values, limits, and version compatibility.
2. Safety Validator: validates age appropriateness, physical safety, privacy, forbidden content, and contextual constraints.

Failure at either gate means reject the Quest and use a safe fallback. No provider, prompt, demo mode, or administrator shortcut may bypass these gates.

### DEC-004 — The competition target uses explicit official runtime profiles

Wonder Quest's runtime profiles are:

- A — official default: ESP32-S3 -> agent_link -> BLE -> ROROLEE App -> TiDB Agent Stack -> ROROLEE App -> BLE -> ESP32-S3. The competition briefing explicitly assigns ROROLEE App the responsibility to send messages to Agent Stack.
- B — official advanced path: agent_link WiFi -> TiDB Agent interface -> self-built Agent (UNVERIFIED until real-device validation).
- C — DEV/TEST only: Serial Bridge / Mock Connector -> Mock Agent Stack.

Layer 1 is ESP32-S3 + agent_link; Layer 2 is ROROLEE App in profile A, or another connector only after separate verification; Layer 3 is TiDB Agent Stack for Agents, Sessions, Turns, Skills, Tools, State, Memory, Trace, files, and artifacts. The agent_link -> BLE -> ROROLEE App connection is confirmed. Board A Camera image upload remains UNVERIFIED and must not be inferred.

Core domain rules remain behind explicit adapters. The existing FastAPI work is not a competition default chain; it is retained only as an optional Custom Service, Tool, or experiment path pending a later verified decision.

### DEC-005 — Use Adapter plus Mock while the official chain is untestable

When the official device, ROROLEE/Device Control App, compatible connector, or Agent Stack deployment cannot be tested, development must continue through stable interfaces, adapters, fakes, mocks, fixtures, and contract tests. Untestable official behavior must not be invented and embedded as fact. Assumptions must be labeled and isolated behind adapters.

The default development topology is profile C: Serial Bridge / Mock Connector -> Mock Agent Stack. A real Agent Stack path is enabled only after the contract and access gates pass.

### DEC-006 — ESP32, bridge, and Agent implementations are replaceable

ESP32/device access, ROROLEE/Device Control/connector integration, and Agent/model providers must be replaceable implementations behind explicit interfaces and configuration. Core domain logic must not import vendor-specific SDKs, protocols, model names, endpoints, or credentials directly. Replacing one implementation must not require rewriting the core state machine.

### DEC-007 — The first Vertical Slice is FIND_GREEN

The first end-to-end Vertical Slice is FIND_GREEN. Its minimum loop is: issue the green-object quest, accept a camera/image input, verify the presence of green through the current verification adapter, apply deterministic success/failure rules, update core state, and persist the required result. Other quest types must not displace this slice before it is demonstrably complete.

### DEC-008 — TiDB owns the Persistent World

TiDB is the authoritative persistence layer for the Persistent World: player progress, quest history, discoveries, durable world state, and required audit metadata. In-memory state and caches may accelerate execution but must not become the long-term source of truth. Schema evolution and idempotent writes must be considered from the first slice.

Using Agent Stack as the primary cloud Agent platform does not transfer deterministic World ownership to an LLM. Whether persistence is reached through Agent Stack state/memory, a verified Tool, or a Custom Service boundary must be decided from verified contracts and must preserve deterministic updates and idempotency.

### DEC-009 — Raw children's video is not persistently stored

Raw video involving children must not be persistently saved to TiDB, object storage, logs, analytics, backups, or model-training datasets. Process media transiently and retain only the minimum necessary derived result and metadata. Temporary media must have a defined short lifetime and deletion path. Any exception requires explicit human approval plus a privacy and security review.

### DEC-010 — Do not implement concrete hardware drivers at the current stage

Until the target hardware and official interfaces are available and testable, do not implement concrete GPIO, camera, BLE, serial, firmware transport, ESP32 board, or ROROLEE-specific drivers. At this stage, only interfaces, adapters, mocks, simulators, protocol-neutral contracts, and contract tests are allowed. Driver work begins only after hardware/API availability and a documented decision update.

### DEC-011 — Agent Stack integration is contract-first

TiDB Agent Stack is the primary cloud Agent platform for the competition target. Every real Agent Service API call must be derived from the official `agent-stack-developer` Skill's bundled `references/openapi.yaml`.

For each operation, verify the exact method, path, operation-level security, headers, request schema, success response, documented errors, idempotency behavior, and streaming semantics. Do not guess endpoints, credentials, field names, or response events from experience, examples, route prefixes, or old documentation. If the OpenAPI contract and another source disagree, record the conflict and follow the operation-specific OpenAPI definition until the owner approves a different interpretation.

Secrets such as Agent Stack API keys must stay in environment variables or a secret manager and must not enter firmware, source files, logs, fixtures, screenshots, or chat transcripts.

### DEC-012 — Limited freeze waiver for TASK-003 Phase 1

**Owner-approved date:** 2026-08-27

**Baselines:** Architecture commit `97c482a` / tag `wonder-quest-v1.3-architecture`; TASK-002 commit `b7ab567` / tag `wonder-quest-task-002-accepted`.

The Architecture Migration freeze is not generally lifted. A limited waiver is approved only for `TASK-003 Phase 1 — Application Ports Only`.

The approved scope is limited to:

- `DeviceTransport` Protocol, with only `send_action(action: DeviceAction) -> None`;
- `AgentStackPort` Protocol;
- `QuestProviderPort` Protocol;
- `VerifierPort` Protocol;
- `WorldRepositoryPort` Protocol, limited to event-persistence semantics;
- opaque integration-layer string wrappers named `AgentStackProjectId`, `AgentStackAgentId`, `AgentStackSessionId`, and `AgentStackTurnId`;
- port contract tests, dependency-direction tests, and ID-isolation tests;
- the TASK-003 task card and an implementation report written only after implementation and tests complete.

TASK-002 Domain Contract is immutable during this phase. Nothing under `backend/app/domain/**` may be modified. Application Ports may depend on Domain contracts, but Domain must not import Application Ports. Agent Stack IDs must remain integration types and must never be converted to or represented as Domain UUIDs.

The following remain frozen and require separate Owner approval: adapters, mocks/fakes, application services, FIND_GREEN application flow, Quest Engine/FSM, Safety implementation, Serial, COM15, BLE, agent_link, ROROLEE, real Agent Service API HTTP clients, authentication, headers, NDJSON parsing, live calls, TiDB implementation, firmware, simulator behavior, and new FastAPI routes. DeviceTransport must not invent an upstream device-input envelope. WorldRepositoryPort must not invent WorldState, WorldDelta, or a TiDB schema.

`AgentStackPort` must be derived from the `agent-stack-developer` Skill's bundled `references/openapi.yaml`, but Phase 1 may define interfaces and integration types only. The Agent Stack Console / BASE_URL / credential / official Projects → Agents → Session → Turn → NDJSON Hello World Gate still blocks every real Agent Stack adapter or runtime integration. No live-service compatibility may be claimed before that Gate succeeds.

**Reason:** preserve forward progress on stable dependency boundaries without turning unverified runtime behavior into production code.

**Impact:** TASK-003 Phase 1 may begin after its task card is approved, while all implementation beyond Ports remains blocked.

**Risks:** premature interfaces may need revision after live OpenAPI/Console validation; ID-name overlap with Domain UUID fields can cause accidental mixing. These risks are contained by opaque integration types, dependency tests, and the prohibition on adapters.

**Rejected alternative:** fully lifting the migration freeze before Console/Hello World evidence, because that would permit unverified Agent Stack, connector, or hardware assumptions to enter the codebase.

### DEC-013 — Limited runtime integration waiver for TASK-005

**Owner-approved date:** 2026-08-28

**Baselines:** Architecture commit `97c482a` / tag `wonder-quest-v1.3-architecture`; TASK-002 Domain commit `b7ab567` / tag `wonder-quest-task-002-accepted`; TASK-003 Ports commit `b94e4a3` / tag `wonder-quest-task-003-accepted`; TASK-004 orchestration commit `9d02353`; accepted Camera commit `77dbb87` / tag `wonder-quest-hw-camera-accepted`.

The Architecture Migration freeze is not generally lifted. A narrow runtime waiver is granted only for `TASK-005 — agent_link / ROROLEE Minimal Integration Boundary`, and implementation still requires separate final Owner approval after the TASK-005 task card and this decision are reviewed.

The only approved runtime path is:

```text
ESP32-S3
→ agent_link
→ BLE
→ ROROLEE App
→ BLE
→ agent_link
→ ESP32-S3
```

TASK-005 may create one separate minimal ESP-IDF firmware project, vendor the audited `agent_link` component byte-for-byte into that project, build and flash it, observe BLE lifecycle state, and attempt exactly one source-framed semantic proof:

```text
DEVICE_HELLO
→ APP_PING
→ DEVICE_PONG
```

`DEVICE_HELLO` and `DEVICE_PONG` use `AGENT_EVT_CUSTOM`. `APP_PING` may use only the source-defined Generic I/O OUT/actuator path. These are TASK-005 test payloads, not Domain contracts. No new wire command ID, BLE service, characteristic, or private framing may be created.

The ignored/untracked `external/Agent_link` directory must not remain an implicit build dependency. The audited component may be copied to `firmware/task005_agent_link_rorolee_min/components/agent_link/` only if every copied byte matches the recorded source manifest. The SDK source must not be edited, and `external/Agent_link` must remain untouched. Source provenance, license, source snapshot hash, and copied-file manifest/hash must be recorded. Any mismatch is a mandatory stop.

Capability declarations must remain semantically honest. TASK-005 must not advertise a physical sensor, actuator, screen, camera, microphone, speaker, or other capability merely to unlock ROROLEE UI behavior. A test-only Generic I/O endpoint does not authorize setting a false hardware capability bit. If `caps=0` is rejected, or the App requires an undocumented or false capability declaration, stop with `BLOCKED_BY_ROROLEE_RUNTIME`.

ROROLEE is the acceptance endpoint. Before `APP_PING` / `DEVICE_PONG`, runtime evidence must prove that the official ROROLEE App is available, exposes a discovery/binding path, detects and connects the device, subscribes to `0xFFC4`, receives the manifest, exposes a supported Generic I/O OUT control path, and can observe `AGENT_EVT_CUSTOM` or another source-defined output path. If this requires unavailable account permission, QR code, product registration, cloud configuration, Agent Stack, or an undocumented credential, stop with `BLOCKED_BY_ROROLEE_RUNTIME`. A custom phone app, nRF Connect acceptance substitution, Agent Stack bypass, or invented private command is prohibited.

`AGENT_STATE_READY` alone is not evidence of encryption, capability handshake, notification readiness, or successful App control. Evidence must separately record BLE GAP connection, SDK state, `0xFFC4` subscription, manifest delivery, and actual message observation. Payloads must be short UTF-8 strings, the negotiated ATT MTU must be recorded, fragmentation must not be assumed, sends are one-shot, automatic write retries are prohibited, and ambiguous send results are not success.

TASK-005 must not initialize LCD, Camera, Audio, SD, or GPIO feature logic and must not modify accepted bring-up projects, configurations, commits, or tags. Backend Domain, Application Ports, TASK-004 application behavior, and backend runtime remain immutable.

The following remain frozen: Agent Stack and its adapters, HTTP/auth/NDJSON, TiDB, FIND_GREEN integration, Camera upload, Cloud Vision, MOSS, production Safety, composite hardware firmware, backend Domain/Application changes, and TASK-006 or later work.

**Reason:** obtain the smallest real ROROLEE/agent_link evidence without allowing unverified App, cloud, protocol, or hardware assumptions to spread into the application architecture.

**Stop line:** after the TASK-005 governance files are updated, do not implement, build, or flash until final Owner implementation approval. During implementation, stop immediately at any source mismatch, dishonest capability requirement, or ROROLEE runtime gate failure.

### DEC-014 — Pin the latest agent_link upstream candidate without rewriting TASK-005 proof

**Owner-approved date:** 2026-08-28

**Upstream candidate baseline:** official repository `DeotalandDev/Agent_link`, default branch `main`, commit `f4908e58d02ea1a1137a905a1d34ea05d6620d66` (`feat:prompt text to app`), parent `3c93ecfcdc473c952a0e85d9797c2663e9ba7d87`. The remote `origin/main` ref was read-only verified at this commit on 2026-08-28. Because `idf_component.yml` still declares `0.1.0`, all future evaluation must identify this candidate by full commit SHA, not by component version alone.

`f4908e58d02ea1a1137a905a1d34ea05d6620d66` is the new **upstream candidate baseline** for subsequent source review and a separately approved dynamic-prompt round-trip Gate. Candidate status does not mean accepted project baseline, vendored-source migration, build/runtime acceptance, ROROLEE App verification, or hardware execution authorization. No implementation, build, flash, App control, Agent call, Generic I/O command, or production `DeviceTransport` work is authorized by this decision.

The TASK-005 frozen snapshot remains an immutable historical runtime proof at project commit `2a0e21a` / tag `wonder-quest-task-005-runtime-proof`. Its vendored 17-file `agent_link` component was read-only verified byte-for-byte against upstream parent `3c93ecfcdc473c952a0e85d9797c2663e9ba7d87`. It must not be overwritten, rebased, re-vendored, rewritten, or relabeled as the `f4908e58` candidate. Its existing checkpoint, provenance, manifests, runtime report, commit, and tag retain their original meaning.

Any later adoption of `f4908e58` must use a new task-scoped path and new provenance/runtime evidence after explicit Owner approval. It must preserve the TASK-005 directory and Git history unchanged, record the full upstream SHA, and separately validate the Device -> prompt -> Agent -> hardware-command -> Device round trip. `AL-001` and `AL-002` remain open; neither the new prompt entry point nor manifest/schema metadata is final hardware authority. Firmware-side deterministic validation remains mandatory before any real hardware action.

**TASK-006 governance re-review (Owner-authorized 2026-08-28):** read-only review of the exact candidate confirms that it adds `AGENT_EVT_PROMPT = 4`, `agent_link_push_prompt()`, and an upstream camera example whose intended chain is firmware-authored prompt -> App forwarding -> Agent -> AI-visible `camera0` -> Generic I/O `0x33` -> device callback. This is **SOURCE VERIFIED / RUNTIME UNVERIFIED** evidence that an official Agent-mediated platform-loop candidate exists. It supersedes the broad inference that the platform is blocked merely because no official programmable loop exists.

Platform-loop existence is not safe execution authorization. The example's `camera0` descriptor omits `audience` and therefore remains default `AGENT_AUD_AI`; the candidate provides no Wonder Quest closed-command envelope, user/device binding, deterministic allowlist and argument/state validation, or final hardware-execution receipt. Queued prompt send is not App acceptance, Agent completion, command delivery, callback completion, or hardware completion. The governing candidate verdict is therefore `BLOCKED_BY_AGENT_TO_DEVICE_EXECUTION_AUTHORITY_CONTRACT`.

`BLOCKED_BY_ROROLEE_CONNECTOR_EXECUTION_CONTRACT` is not a checkpointed tracked label. If used to mean that no official Agent-mediated loop exists, it is superseded. If used to mean that secure Agent/Connector-to-device authorization and final execution semantics remain undefined, that substance is retained under `BLOCKED_BY_AGENT_TO_DEVICE_EXECUTION_AUTHORITY_CONTRACT`. The existing `BLOCKED_BY_ROROLEE_APPLICATION_DOWNLINK_CONTRACT` remains only for an unverified backend Application `DeviceTransport` mapping: a firmware-originated prompt does not implement `DeviceTransport.send_action()`.

`BLOCKED_BY_USER_SCOPED_SCREEN_ENDPOINT_CONTRACT` and AL-002 remain valid for the specific canonical USER-only `screen0` mapping because `f4908e58` does not change synthetic endpoint registration or audience behavior. They are not the global blocker for platform-loop existence. AL-001 remains OPEN because the new prompt API uses the existing transport readiness surface and returns queued-for-send without adding a notification-readiness or delivery-receipt contract.

This re-review is a documentation-only governance allowance. Production `DeviceTransport` remains NOT APPROVED. It does not authorize candidate adoption, vendoring, implementation, build, flash, ROROLEE/App control, Agent invocation, Generic I/O execution, firmware modification, or a dynamic-prompt Runtime Gate. The TASK-005 frozen runtime proof at project commit `2a0e21a` / tag `wonder-quest-task-005-runtime-proof`, including its vendored source and provenance, remains unchanged.

**Reason:** upstream added the official Device-to-Agent prompt entry point after the source used by TASK-005, so new work needs an exact candidate SHA while the earlier real-device evidence remains reproducible and historically honest.

**Impact:** future agent_link review starts from `f4908e58`; TASK-005 remains valid only as proof of the older runtime snapshot and is not silently upgraded.

**Risks:** upstream may move again; ROROLEE behavior is not source-auditable here; the new prompt path may be mistaken for end-to-end safety authorization; candidate and historical evidence may be conflated. Full-SHA pinning, separate task paths, explicit evidence labels, and the existing firmware-side authority rule contain these risks.

**Rejected alternative:** replacing the TASK-005 vendored component or rewriting its checkpoint in place, because that would destroy the provenance-to-runtime-evidence link and make the historical proof non-reproducible.

### DEC-015 — Fast Demo Architecture Waiver

**Owner-approved date:** 2026-08-28

For competition Demo acceleration, the approved Fast Demo mainline is:

```text
ESP32-S3
↕ USB Serial / JSONL
PC Bridge
↕ HTTPS
TiDB Agent Stack
```

ROROLEE is not required on this Demo path. The ROROLEE / agent_link investigation is paused and is not a blocker for the Fast Demo. Existing TASK-005 and TASK-006 evidence remains historically valid and must not be rewritten as either failure or production acceptance.

The PC Bridge is a DEV/DEMO connector, not a production connector decision. It owns deterministic orchestration, `ActionGuard`, and protocol translation at the Demo integration boundary. It must treat serial input and all Agent/LLM output as untrusted, validate them against a closed allowlist and current state, and fail closed on malformed, unexpected, duplicated, stale, or unauthorized input.

TiDB Agent Stack remains the cloud Agent/AI runtime. It may generate personality feedback and support Agent sessions, turns, tools, skills, state, and memory within verified contracts. It does not gain reward, authoritative game-state, or hardware-execution authority.

ESP32-S3 owns sensing, local hardware execution, and final device-side validation. The first Demo uses local deterministic green verification and does not depend on Cloud Vision. No LLM output may directly cause a device action without PC-side validation and final device-side validation.

Wonder Quest Domain/Application remains authoritative for game state, verification-to-event mapping, reward issuance, and World updates. In particular, `VERIFY_SUCCESS` and the `ADD_TREE` reward must be produced only through deterministic Application/Domain rules; neither the PC Bridge transport layer nor an LLM may invent or directly mutate them.

The waiver is limited to one `FIND_GREEN` Fast Demo Vertical Slice. It does not authorize ROROLEE, `screen0`, Generic I/O `0x33`, Cloud Vision, medical or treatment claims, persistent storage of raw children's media, or a broader production transport design. Raw child media must remain transient and must not be persisted.

**Reason:** the official ROROLEE path still has open delivery, routing, readiness, endpoint-authority, and production `DeviceTransport` questions. Those questions are not required to demonstrate the accepted Wonder Quest deterministic loop with real ESP32-S3 sensing/display and TiDB Agent Stack personality feedback.

**Impact:** `TASK-006` is checkpointed and paused; `TASK-007 — Fast Demo Vertical Slice` may begin under this narrow architecture waiver after its task card is reviewed. Profile A and the TASK-006 investigation remain available for later work but no longer govern Fast Demo sequencing.

**Risks:** the Demo connector may be mistaken for production architecture; USB tethering hides deployment and offline constraints; two validation boundaries can drift; Agent Stack latency or failure can degrade presentation after authoritative reward state has already changed. Keep the connector explicitly DEV/DEMO, version the JSONL contract, make feedback non-authoritative, define timeout/fallback behavior before implementation, and preserve event ordering and idempotency evidence.

**Deferred production questions:** device identity and binding, authentication, encryption, reconnect behavior, delivery receipts, retry/idempotency, offline operation, observability, update strategy, deployment topology, and the final ROROLEE-versus-direct transport choice remain undecided.

**Rejected alternative:** continuing to make ROROLEE closure a prerequisite for the competition Demo, because it couples the demonstrable product loop to unresolved connector contracts without adding authority or safety value to the one-slice Demo.

## Current migration freeze

The project remains in an Architecture Migration / Baseline Alignment freeze. Until the resume gates in `ARCHITECTURE_MIGRATION_CHECKPOINT.md` pass, allowed changes are limited to baseline documentation, read-only inspection, environment validation, official Skill installation/verification, non-mutating Hello World diagnostics explicitly authorized by the owner, the narrow TASK-003 Phase 1 exception defined by DEC-012, the narrow TASK-005 runtime exception defined by DEC-013 after its separate final implementation approval, and the one-slice Fast Demo exception defined by DEC-015.

Do not start or continue any TASK-003 work beyond DEC-012, any TASK-005 work beyond DEC-013, work beyond the TASK-007 boundary established by DEC-015, other feature development, broader ROROLEE/ESP32 integration, unrelated hardware drivers, or new business APIs during this freeze. DEC-015 permits only the governed Fast Demo Agent Stack and ESP32/PC Bridge integration described there. Existing accepted software and hardware artifacts must be preserved without cleanup or reinterpretation.

## Conflict handling

If PRD, architecture notes, generated tasks, code, or model advice conflicts with this file, do not silently choose one. Report the exact conflict to the project owner. The most recently human-approved decision record governs after this file is explicitly updated.
