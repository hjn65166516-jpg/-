# Wonder Quest Architecture Migration V1.2 Baseline — V1.3 Runtime Profile Addendum

> Checkpoint time: 2026-08-27 12:39:27 +08:00
> Project path: `D:\黑客松`
> Mode: documentation-only architecture migration; feature development frozen

> Concurrency note: during final installation, an independently created
> `ARCHITECTURE_MIGRATION_CHECKPOINT.md` appeared in the project. It is preserved
> byte-for-byte as the pre-migration filesystem snapshot. This file is the
> non-destructive V1.2 outcome record and does not replace that snapshot.

## Current Runtime Profiles

- A 官方默认：ESP32-S3 -> agent_link -> BLE -> ROROLEE App -> TiDB Agent Stack -> ROROLEE App -> BLE -> ESP32-S3。
- B 官方高级：agent_link WiFi -> TiDB Agent 接口 -> 自建 Agent，仍需真机验证。
- C DEV/TEST：Serial Bridge / Mock Connector -> Mock Agent Stack。

The agent_link -> BLE -> ROROLEE App connection is confirmed. Board A Camera image upload remains UNVERIFIED; do not infer its behavior. UAK stays on the phone/Connector/secure-host layer and never enters ESP32.

`Wonder_Quest_技术架构_V1.1.docx` remains read-only and is obsolete/retired. The current technical architecture document is `Wonder_Quest_技术架构_V1.3.docx`.

## 1. Why this checkpoint exists

The V1.1 PRD and technical architecture made `ESP32 -> self-built Wi-Fi HTTPS Backend -> TiDB/AI` the product's primary chain and treated `agent_link -> ROROLEE` as a parallel competition integration. The competition target is now being realigned to the official three-layer model:

1. ESP32-S3 + `agent_link`
2. ROROLEE / Device Control App / compatible connector
3. TiDB Agent Stack

This is a baseline correction, not permission to implement the integration. The immediate goal is to stop further work from encoding the old primary-chain assumption.

## 2. Repository and Git snapshot

- `D:\黑客松` exists and was readable at checkpoint time.
- It is **not a Git repository**: there is no discoverable `.git` root, current branch, commit hash, or Git status.
- Therefore no checkpoint commit or tag was created, and Git was not initialized automatically.
- V1.1 source documents are retained unchanged. V1.2 is written as new files so the old baseline remains recoverable.
- Several source/test files have timestamps around 11:51-11:52 on the checkpoint date, while `IMPLEMENTATION_REPORT.md` is older. This is evidence of an incomplete or externally modified work state, so no code cleanup, rollback, commit, or ownership claim is safe in this migration.

### Baseline hashes before migration

| File | SHA-256 |
| --- | --- |
| `Wonder_Quest_技术架构_V1.1.docx` | `D9C5A592F789B2C0A8F236D5D011DDEF1436CABB53AA6012B675CD660C9B9AA6` |
| `Wonder_Quest_PRD_V1.1.docx` | `B35EA0C4DC978AC912A1E615C7DAAAEFFBD669CBD26CA55C5115B8F2A7C5E516` |
| `DECISIONS.md` | `A4A537EA4B2136C86280F4A98F4D92B8893FE41C9FC0A254E4EFED9934CB6ED8` |
| root `TASK-001.md` | `0D0197C179621E01BBF99CFC1EB01C3B16527DD788B4B7FF09B31D7B888BF2A8` |
| `ai-workflow/current/TASK-002.md` | `FA338380D3F40696BAE94738616B308286862497C13DFE6094D1D531A9200E72` |

## 3. Test snapshot

### Historical evidence

`IMPLEMENTATION_REPORT.md` records TASK-001 verification as `6 passed in 0.37s` in a temporary Python 3.12 virtual environment, plus a successful package check and `/health` smoke test. This is historical evidence, not a new run.

### Current reproduction attempt

- No project-local `.venv` exists.
- The temporary environment named in the historical report still has a launcher file, but its base Python executable no longer exists, so it cannot start.
- The available isolated document runtime does not contain `pytest`, FastAPI, or the project's runtime dependencies.
- Result: the current test suite was **not reproducible in this checkpoint without installing dependencies**. No dependency installation was performed because this task is a documentation-only migration.

## 4. Task status ruling

### TASK-001

- Preserve all existing TASK-001 code, tests, reports, and boundaries.
- Historical acceptance evidence exists in `IMPLEMENTATION_REPORT.md` and `TASK-001-REVIEW.md`.
- This migration does not alter TASK-001 application code.

### TASK-002

The requested premise that TASK-002 is fully completed is not supported by the inspected files:

- `ai-workflow/current/TASK-002.md` says `READY FOR CODEX CLI`.
- `IMPLEMENTATION_REPORT.md` says TASK-002 was not started.
- README claims the repository contains TASK-002 strict domain contracts, but no `backend/app/domain/` files or TASK-002 contract tests were present at checkpoint time.
- `backend/app/` and modified tests indicate a partial path migration or other in-progress work.

Ruling: preserve every existing TASK-002-related artifact, but record status as **task card present; implementation incomplete or inconsistent; frozen pending reconciliation**. Do not overwrite, complete, or roll back it during this migration.

### TASK-003

TASK-003 is redefined at the planning level as **Agent Stack Integration Boundary**. It is not started by this checkpoint. Its first responsibility will be to define a contract-derived boundary between Wonder Quest domain logic and Agent Stack, not to implement TiDB persistence directly from guessed endpoints.

## 5. Old baseline and target baseline

### Replaced from V1.1

- Product primary chain: `ESP32 -> self-built HTTPS Backend -> TiDB/AI`.
- ROROLEE/agent_link as merely a parallel or optional path; ROROLEE App is the official default bridge in profile A.
- Directly designed custom backend endpoints treated as the primary device protocol.
- Development sequencing that begins with ESP32-to-FastAPI networking before Agent Stack access is proven.

### Target in V1.3 alignment

- Competition runtime profile A: ESP32-S3 + agent_link -> BLE -> ROROLEE App -> TiDB Agent Stack -> ROROLEE App -> BLE -> ESP32-S3.
- Advanced profile B: agent_link WiFi -> TiDB Agent interface -> self-built Agent (UNVERIFIED).
- DEV/TEST profile C: Serial Bridge / Mock Connector -> Mock Agent Stack.
- Development runtime: profile C Serial Bridge / Mock Connector -> Mock Agent Stack; real paths require access and contract gates.
- Existing FastAPI code: retained, but not a competition default chain; only an optional Custom Service / Tool / experiment path pending later verified design.
- Real Agent Service calls: derived only from the official `agent-stack-developer` Skill's `references/openapi.yaml`.

## 6. Preserve, migrate, retire, verify

### Preserve

- Non-medical positioning and neurodiversity-friendly product language.
- Deterministic FSM, rewards, permissions, and World updates.
- Quest Schema then Safety validation.
- FIND_GREEN as the first Vertical Slice.
- Local HSV first for FIND_COLOR, with a verified cloud path only as fallback.
- TiDB as the Persistent World source of truth.
- Idempotency by stable IDs and duplicate-safe writes.
- Raw-child-video prohibition and minimum derived-data retention.
- Hardware Gate before concrete drivers.
- Adapter, Fake, Mock, fixture, and contract-test boundaries.

### Migrate

- Device transport responsibilities into the `agent_link` device boundary.
- Phone/desktop connector responsibilities into a ROROLEE / Device Control / compatible connector boundary.
- Cloud Agent orchestration into Agent Stack Projects, Agents, Sessions, Turns, Skills, Tools, State, Memory, files, and artifacts.
- Existing FastAPI boundary into a non-primary connector/Custom Service/Tool role.
- TASK-003 into Agent Stack Integration Boundary.

### Retire as primary assumptions

- ESP32 direct-to-FastAPI HTTPS as the product's required main chain.
- ROROLEE being optional in the sense that the official target route can be ignored.
- ROROLEE being mandatory in the sense that no compatible connector may exist.
- Guessed Agent Stack endpoints, auth rules, request fields, response events, or SDK behavior.

### Still to verify

- Competition-specific `agent_link` repository, branch/commit, and differences from the public repository.
- ROROLEE App sign-in, supported device capabilities, and competition account requirements.
- Board A Camera image upload path and retention behavior.
- Agent Stack Console access, deployment base URL, User API Key, project, agent, and operation-level permissions.
- The exact installed `agent-stack-developer` Skill version and bundled `openapi.yaml` checksum.
- Bridge choice for the competition demo: ROROLEE, official Device Control App, or approved compatible connector.
- Whether and how deterministic World updates reach TiDB through Agent Stack state/memory, a Tool, or a Custom Service.
- Actual hardware PSRAM, camera, audio, GPIO, power, and network constraints.

## 7. Frozen scope

Until the resume gate passes:

- Do not implement ESP32, `agent_link`, ROROLEE, Device Control, compatible connector, or Agent Stack production code.
- Do not touch concrete camera, audio, BLE, Wi-Fi, GPIO, serial, or board drivers.
- Do not add or guess Agent Service endpoints.
- Do not begin TASK-003.
- Do not complete, revert, or refactor the partial TASK-002 state.
- Do not change the core product definition, FIND_GREEN slice, Schema/Safety boundary, privacy rules, idempotency rules, or Persistent World ownership.

## 8. Resume-development gates

All gates are required unless the owner explicitly records a waiver:

1. **Baseline gate** — Owner reviews and approves `DECISIONS.md`, Architecture V1.2, PRD V1.2, and this checkpoint as a consistent set.
2. **State gate** — Reconcile TASK-002's real implementation status and rerun its acceptance tests in a reproducible environment; do not infer completion from README text.
3. **Skill gate** — Install and verify the official `agent-stack-developer` Skill. Record source repository, commit/version, install location, and the SHA-256 of `references/openapi.yaml`.
4. **Access gate** — Confirm Agent Stack Console access and securely provision `AGENT_STACK_BASE_URL` plus `AGENT_STACK_USER_API_KEY` (UAK). Do not store the UAK in the repository, firmware, logs, or chat.
5. **Contract gate** — Read the installed Skill and use its bundled `openapi.yaml` as the operation-level source of truth. Resolve any conflict before coding.
6. **Hello World gate** — Observe a real, successful sequence: Projects -> Agents -> Session -> Turn -> NDJSON terminal event. Record only redacted request metadata and the success signal; never record the key.
7. **Boundary gate** — Approve the TASK-003 Agent Stack Integration Boundary: ports/adapters, Fake Device, Mock Bridge, Mock/Real Agent Stack switch, error mapping, idempotency, timeouts, and secret ownership.
8. **Hardware gate** — Confirm target board, PSRAM, camera/audio, GPIO, power, and supported `agent_link` capabilities before any concrete driver work.

## 9. Next execution checklist

1. Owner approves or amends this V1.2 baseline.
2. Restore a reproducible Python test environment and reconcile TASK-002 status.
3. Install/verify `agent-stack-developer`; record `openapi.yaml` hash.
4. Obtain Console, BASE_URL, and UAK through a secure channel.
5. Run the contract-derived Projects -> Agents -> Session -> Turn -> NDJSON Hello World.
6. Draft and review TASK-003 as an integration-boundary task card only.
7. Resume code changes only after all applicable gates are recorded as passed.

## 10. Official evidence used for this migration

- Agent Stack Developer Kit: `https://github.com/mem9-ai/agent-stack-dev-guide`
- Agent Link device SDK/reference firmware: `https://github.com/DeotalandDev/Agent_link`
- Agent Stack bridge example: `https://github.com/you06/esp32-agent-lcd`

Verified boundary notes at checkpoint time:

- The Developer Kit names its bundled `references/openapi.yaml` as the single source of truth and requires BASE_URL plus a User API Key for ordinary product calls.
- Its first-turn flow is Projects -> Agents -> Session -> Turn, with the Turn consumed as ordered NDJSON until a terminal event.
- The public `Agent_link` repository implements BLE today; Wi-Fi/USB transport backends are scaffolding, so V1.2 does not depend on an unverified `agent_link` Wi-Fi path.
- The bridge example keeps the User API Key on the bridge, not in firmware, and demonstrates a connector between an ESP32-class device and Agent Stack.
