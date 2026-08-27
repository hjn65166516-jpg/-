# Wonder Quest — Locked Project Decisions

> Status: ACTIVE / LOCKED
> Last updated: 2026-08-27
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

## Current migration freeze

The project is in an Architecture Migration / Baseline Alignment freeze. Until the resume gates in `ARCHITECTURE_MIGRATION_CHECKPOINT.md` pass, allowed changes are limited to baseline documentation, read-only inspection, environment validation, official Skill installation/verification, and non-mutating Hello World diagnostics explicitly authorized by the owner.

Do not start or continue TASK-003, feature development, real Agent Stack integration, ROROLEE integration, ESP32 integration, hardware drivers, or new business APIs during this freeze. Existing TASK-001 and partial/in-progress TASK-002 artifacts must be preserved without cleanup or reinterpretation.

## Conflict handling

If PRD, architecture notes, generated tasks, code, or model advice conflicts with this file, do not silently choose one. Report the exact conflict to the project owner. The most recently human-approved decision record governs after this file is explicitly updated.
