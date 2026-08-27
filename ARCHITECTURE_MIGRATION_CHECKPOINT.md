# RETIRED / HISTORICAL SNAPSHOT

> SUPERSEDED BY V1.3 BASELINE
> NOT CURRENT INSTRUCTIONS

# Wonder Quest Architecture Migration Checkpoint

## Checkpoint status

- Checkpoint name: `ARCHITECTURE_MIGRATION_START`
- Checkpoint type: documentation-only filesystem snapshot; **not a Git commit or tag**
- Snapshot time: `2026-08-27T12:50:11.4410813+08:00` (`Asia/Shanghai`)
- Project root: `D:\黑客松`
- Development status: **FROZEN**
- Next-task status: **TASK-003 MUST NOT START**
- Production-code changes made by this checkpoint: none

This document records the exact pre-migration state. It does not approve or implement the proposed V1.2 architecture.

## Why no checkpoint commit/tag was created

The project root is not a Git worktree. All four Git checks returned exit code 128:

```text
git rev-parse --is-inside-work-tree
fatal: not a git repository (or any of the parent directories): .git

git branch --show-current
fatal: not a git repository (or any of the parent directories): .git

git rev-parse HEAD
fatal: not a git repository (or any of the parent directories): .git

git status --porcelain=v1 --branch --untracked-files=all
fatal: not a git repository (or any of the parent directories): .git
```

Therefore:

- current branch: `N/A — no Git repository`
- HEAD commit: `N/A — no Git repository`
- git status: `N/A — no Git repository`
- uncommitted-change classification: impossible to calculate with Git

No `git init`, commit, tag, stash, reset, checkout, clean, file overwrite, or rollback was performed.

## Baseline documents

The PRD and Architecture DOCX files were read directly from `word/document.xml`, including paragraphs inside tables. No Word/LibreOffice/COM/PDF conversion or document write was performed.

| Baseline | Declared status/version | SHA-256 |
|---|---|---|
| `Wonder_Quest_PRD_V1.1.docx` | PRD V1.1 | `B35EA0C4DC978AC912A1E615C7DAAAEFFBD669CBD26CA55C5115B8F2A7C5E516` |
| `Wonder_Quest_技术架构_V1.1.docx` | Technical Architecture V1.1 | `D9C5A592F789B2C0A8F236D5D011DDEF1436CABB53AA6012B675CD660C9B9AA6` |
| `DECISIONS.md` | ACTIVE / LOCKED; last updated 2026-08-27 | `A4A537EA4B2136C86280F4A98F4D92B8893FE41C9FC0A254E4EFED9934CB6ED8` |
| root `TASK-001.md` | TASK-001 execution card | `0D0197C179621E01BBF99CFC1EB01C3B16527DD788B4B7FF09B31D7B888BF2A8` |
| `ai-workflow/current/TASK-001.md` | alternate/current workflow record | `BEE9989517770195395125AE9C13B1E173D29EA9EBFC1C9ECE008C7446E1143A` |
| `ai-workflow/current/TASK-002.md` | READY FOR CODEX CLI; not accepted | `FA338380D3F40696BAE94738616B308286862497C13DFE6094D1D531A9200E72` |
| `IMPLEMENTATION_REPORT.md` | TASK-001 report only | `77E159B91603CC7A287112062B5E4EBCE6445483CB07463869C3296012A118A3` |

The current governing decision file remains `DECISIONS.md`. The proposed official three-layer architecture is not an active implementation baseline until DECISIONS and both V1.2 documents are approved.

## TASK status at checkpoint

### TASK-001 — accepted behavior preserved

- Human/workflow status: previously ACCEPTED.
- Current FastAPI behavior: only `GET /health`.
- Current response: HTTP 200 with `{"status":"ok","service":"wonder-quest"}`.
- Configuration and basic logging remain dependency-free at import time.
- Provider/repository boundaries and simulator/firmware placeholders remain non-business placeholders.
- Regression result at this checkpoint: all six existing TASK-001 tests pass.

Important path drift: the accepted report names `backend/main.py`, `backend/config.py`, and related flat paths, while the current filesystem contains their equivalent implementations under `backend/app/`. The behavior is preserved, but the TASK-001 report is no longer an exact description of current paths.

### TASK-002 — not complete and not accepted

The task card is preserved, but the required Domain Contract result does not exist at this checkpoint:

- no `backend/app/domain/`;
- no `backend/app/schemas/` README;
- no contract tests;
- no `tests/fixtures/find_green.json`;
- no TASK-002 section in `IMPLEMENTATION_REPORT.md`;
- no DeepSeek/GLM TASK-002 review or final ACCEPT.

An interrupted Codex CLI run left a **partial path migration** dated 11:51–11:52:

- added/moved current app code to `backend/app/`;
- updated test imports and README launch path;
- added direct `pydantic>=2,<3` dependency;
- left `backend/providers/` and `backend/repositories/` as empty directories;
- changed README to claim strict TASK-002 domain contracts exist, although they do not.

These partial results are preserved exactly. They were not completed, reverted, normalized, or represented as a finished TASK-002.

## Test checkpoint

The unrestricted system Python is Python 3.12.10 but does not contain pytest. No dependency installation was attempted. The existing TASK-001 validation environment recorded in `IMPLEMENTATION_REPORT.md` was reused:

```text
D:\Temp\wonder-quest-task001-final-venv-698e5e7d02ec47ceadebe37e1a8f628d\Scripts\python.exe
Python 3.12.10
pytest 9.1.1
```

Command:

```powershell
$env:PYTHONDONTWRITEBYTECODE = "1"
D:\Temp\wonder-quest-task001-final-venv-698e5e7d02ec47ceadebe37e1a8f628d\Scripts\python.exe -B -m pytest -p no:cacheprovider -q
```

Actual result:

```text
......                                                                   [100%]
6 passed in 0.50s
exit code 0
```

SHA-256 comparison before and after the test found:

- files added by test: none
- files removed by test: none
- files changed by test: none

This proves the current TASK-001 regression suite is green. It does **not** prove TASK-002, because no TASK-002 contract tests currently exist.

## Concurrent modification and temporary-file check

- No `.pytest_cache`, `__pycache__`, `.coverage`, `htmlcov`, `.tmp`, `.temp`, `.bak`, `.log`, `.lock`, or Word lock file was present in the workspace snapshot.
- No workspace file changed during the test/hash comparison window.
- At snapshot time, the host still had multiple long-lived Codex/Node processes (`codex`: 3, `codex-code-mode-host`: 2, command runner: 1, `node`: 6, `node_repl`: 5). Process presence alone does not prove that each process is a writer, so the checkpoint does not claim exclusive workspace ownership.
- Because a previous Codex CLI run demonstrably left partial files and the workspace has no Git history, future migration work must first ensure other AI/CLI writers are stopped or coordinated.

## Frozen scope

### Preserve

- TASK-001 Project Bootstrap
- TASK-002 Domain Contract task card and any current partial artifacts, without claiming completion
- Adapter / Mock / Provider boundaries
- deterministic FSM principle
- Schema + Safety gates
- FIND_GREEN Vertical Slice priority
- Local HSV direction
- idempotency
- privacy constraints
- Fake Device / Mock testing approach

“Preserve” means retain these decisions and artifacts for V1.2 reconciliation. It does not authorize implementation during the freeze.

### Pause

- original TASK-003 TiDB Persistence
- ESP32 → self-hosted HTTPS Backend as the competition primary-link implementation
- concrete ROROLEE integration
- `agent_link` driver
- hardware drivers
- Cloud Vision
- all subsequent feature development

No paused item may be resumed under the old task tree.

## Proposed target runtime architecture — pending Gate approval

The competition target runtime is proposed as the official three-layer architecture:

```text
Layer 1: ESP32-S3 + agent_link
                  ↓
Layer 2: ROROLEE / Device Control App / compatible connector
                  ↓
Layer 3: TiDB Agent Stack
```

Boundary requirements:

- The official three layers are the competition target runtime architecture.
- Domain Core must not import or become strongly coupled to ROROLEE, Device Control App, connector, or Agent Stack SDK/protocol details.
- Development may continue later through `Fake Device + Mock Bridge + Mock/Real Agent Stack`.
- Model/Agent output remains untrusted and may not own the deterministic state machine, rewards, permissions, completion rules, safety boundaries, or direct hardware actions.
- Schema + Safety validation, privacy, idempotency, and the FIND_GREEN priority remain preserved constraints.

### Current-baseline conflict requiring explicit V1.2 resolution

This target is not a drop-in restatement of V1.1:

- Architecture V1.1 makes ESP32 → self-built Wi-Fi HTTPS Backend the primary business path and treats ROROLEE/agent_link as a parallel optional path.
- DEC-004 says the playable core loop and primary business logic must run without ROROLEE and describes ROROLEE as optional.
- The proposed competition target places a ROROLEE/Device Control/compatible connector layer in the official three-layer runtime path.

The conflict is intentionally unresolved at this checkpoint. Gate items 1–3 must state whether the new runtime changes DEC-004 or whether a compatible/mock bridge preserves a non-ROROLEE runnable core while only the competition deployment uses the official path.

## Recovery-development Gate

Before any new TASK-003 begins, all items below must be completed and evidenced:

1. Update `DECISIONS.md` through explicit owner review.
2. Upgrade PRD to V1.2.
3. Upgrade Architecture to V1.2.
4. Install and verify the `agent-stack-developer` Skill.
5. Confirm access to Agent Stack Console.
6. Confirm `BASE_URL` / `UAK`; credentials must not be committed, logged, copied into fixtures, or written into this checkpoint.
7. Run the official flow end to end:
   `Projects → Agents → Session → Turn → NDJSON → assistant_message → turn_finished`.
8. Redefine TASK-003 as `Agent Stack Integration Boundary` only after the official flow is evidenced.

No Gate item was executed by this checkpoint. Installing a skill, contacting Agent Stack, updating documents/decisions, and validating credentials are deliberately deferred.

## Required unresolved architecture decisions

V1.2 work must answer these before implementation resumes:

1. Where does Domain Core execute in the official runtime: inside Agent Stack tooling, in a separate service, or behind the Layer-2 bridge?
2. Does “compatible connector” qualify for the competition target, or is ROROLEE mandatory in production and mocks allowed only in development?
3. How does TiDB Agent Stack relate to DEC-008, which names TiDB as Persistent World Source of Truth? Agent Stack transport/session state is not automatically durable world persistence.
4. What is the retry/idempotency key across Project/Agent/Session/Turn and NDJSON reconnects?
5. Which component enforces Schema and Safety, and how is bypass prevented when Agent Stack emits output?
6. What raw image/audio data crosses Layers 1–3, what is logged by each official service, and what are retention/deletion guarantees?
7. What is the fallback behavior when ROROLEE/Device Control App or Agent Stack is unavailable, especially if DEC-004 remains active?
8. What are the official API versions, rate limits, timeouts, NDJSON ordering guarantees, reconnect rules, and `turn_finished` terminal semantics?

## Rollback and integrity procedure

This checkpoint supports exact **drift detection**, not automatic content restoration:

1. Stop/coordinate all Codex, CLI, and other AI writers.
2. Compare each current file against the SHA-256 manifest below.
3. Treat any mismatch, missing file, or extra production file as post-checkpoint drift.
4. Do not use reset/stash/checkout because no Git baseline exists.
5. Before V1.2 implementation, obtain human approval to create a truly recoverable baseline (for example, initialize Git and commit the reviewed snapshot, or create an immutable external archive). Record its commit/archive identifier back in the migration record.

Without step 5, hashes can prove that content changed but cannot reconstruct prior bytes. This is a material limitation of the current workspace and must not be hidden.

## Pre-checkpoint filesystem manifest

This manifest contains all 23 files that existed immediately before this checkpoint file was added. Empty directories are listed afterward. The checkpoint file cannot include a stable hash of itself without changing that hash.

| Relative path | Bytes | Last write (+08:00) | SHA-256 |
|---|---:|---|---|
| `.env.example` | 100 | 2026-08-27T01:47:18 | `F59B3C737CEE400C372901A7778092C2FFE12A58957D34601310160CDA99EF87` |
| `.gitignore` | 94 | 2026-08-27T01:47:18 | `0999F93A1A901A14E046B4C02CEE8CB7009939624FC5E71B25D6CF57403D398E` |
| `ai-workflow/current/TASK-001.md` | 6373 | 2026-08-27T01:09:42 | `BEE9989517770195395125AE9C13B1E173D29EA9EBFC1C9ECE008C7446E1143A` |
| `ai-workflow/current/TASK-001-REVIEW.md` | 5690 | 2026-08-27T02:04:00 | `CF80209A98D238D7A08F2C73D39F10CCC996DC48BB069D77FBBD610240F04451` |
| `ai-workflow/current/TASK-002.md` | 14269 | 2026-08-27T11:13:05 | `FA338380D3F40696BAE94738616B308286862497C13DFE6094D1D531A9200E72` |
| `backend/__init__.py` | 36 | 2026-08-27T01:47:18 | `09326C6F5A1C592025972CF58272143BCD20BFC926BB0CBEC0F75F61EBB71AB4` |
| `backend/app/__init__.py` | 40 | 2026-08-27T11:51:48 | `BA1F1B247F7F2481047E2BCBE57DB5ED68DA3C92B66DE7F81642C34ADB76EB99` |
| `backend/app/config.py` | 1559 | 2026-08-27T11:51:50 | `5577337CDDB2AFAAB9B2726B3830FB628DAC48E2D68E637BAEC9E67432B5ACD3` |
| `backend/app/logging_config.py` | 460 | 2026-08-27T11:51:52 | `C9C844979EB6FBFAC5DED2B0FE046DF7060C4565E8D195E06222156AAE69CAFA` |
| `backend/app/main.py` | 540 | 2026-08-27T11:51:53 | `32BCB863C95A95AD5B7445B216698902F803B2AB5BF2995C9963D7FCD797954E` |
| `backend/app/providers/__init__.py` | 77 | 2026-08-27T11:51:56 | `E8FD3C3F18BD05B99FB921C81103910ED745C7165D9FA08F8B5FA4DDB681A734` |
| `backend/app/repositories/__init__.py` | 79 | 2026-08-27T11:51:59 | `F7B93B45D542552C92D923BCEE9F2E1C059882407CF6D2B30EC7D020D805C20E` |
| `DECISIONS.md` | 5832 | 2026-08-27T01:02:11 | `A4A537EA4B2136C86280F4A98F4D92B8893FE41C9FC0A254E4EFED9934CB6ED8` |
| `firmware/README.md` | 130 | 2026-08-27T01:47:18 | `CAC1775A3DB44CBE36511E4B9C4F15BEB47E9091028516F5283AC0C2DF96F3BD` |
| `IMPLEMENTATION_REPORT.md` | 4608 | 2026-08-27T01:54:33 | `77E159B91603CC7A287112062B5E4EBCE6445483CB07463869C3296012A118A3` |
| `pyproject.toml` | 539 | 2026-08-27T11:51:44 | `C6B3CAA266A16353CE6436D1F0B2E3AC3AEFF82A4E6A3C04D3FAD422D93729C0` |
| `README.md` | 1199 | 2026-08-27T11:51:45 | `62CE9A6BA055411FE937A3633F85012326519ECAD58AD900A48BA5E796BF271D` |
| `simulator/README.md` | 130 | 2026-08-27T01:47:18 | `2711E2F263C445FB0928847E335C72E668FCE7E1AC5430E9A94A5B854C83191E` |
| `TASK-001.md` | 5931 | 2026-08-27T01:11:17 | `0D0197C179621E01BBF99CFC1EB01C3B16527DD788B4B7FF09B31D7B888BF2A8` |
| `tests/test_config.py` | 1440 | 2026-08-27T11:52:11 | `CA09EBBCEF4BE9DC1AA90165A365B26AA3DFF2EF99CF25248B6BF9675CDDCDE0` |
| `tests/test_health.py` | 485 | 2026-08-27T11:52:13 | `66F19F027292D892C2E3F8622D550BA44998374179C6E7DEB8831D098A00D15D` |
| `Wonder_Quest_PRD_V1.1.docx` | 48243 | 2026-08-27T00:45:12 | `B35EA0C4DC978AC912A1E615C7DAAAEFFBD669CBD26CA55C5115B8F2A7C5E516` |
| `Wonder_Quest_技术架构_V1.1.docx` | 50657 | 2026-08-27T00:39:57 | `D9C5A592F789B2C0A8F236D5D011DDEF1436CABB53AA6012B675CD660C9B9AA6` |

Empty directories preserved at checkpoint:

- `backend/providers/`
- `backend/repositories/`

## Stop declaration

Architecture migration checkpoint creation is complete. Feature development remains frozen. TASK-003, official integration, hardware work, Cloud Vision, document upgrades, Decision updates, Skill installation, Console/UAK checks, and Agent Stack calls were not started.
