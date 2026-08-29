# TASK-001 — Project Bootstrap

## Status

Approved for implementation after conflict review on 2026-08-27.

## Source precedence

Implementation MUST follow these sources in descending priority:

1. `DECISIONS.md`
2. `Wonder_Quest_技术架构_V1.1.docx`
3. `Wonder_Quest_PRD_V1.1.docx`
4. This task

If implementation reveals a conflict with `DECISIONS.md`, stop and report it. Do not reinterpret or bypass the locked decision.

## Conflict review

No blocking conflict was found.

- A PC-first FastAPI skeleton is consistent with DEC-004 and DEC-005 because the core project must be developable without ROROLEE, its App, the official Agent, or the target device.
- Provider and repository package boundaries are consistent with DEC-006 and DEC-008, but TASK-001 must not define domain-specific provider/repository contracts or implement persistence.
- A firmware placeholder is consistent with DEC-010 only while it contains no ESP-IDF project, board configuration, transport, camera, audio, GPIO, BLE, serial, or other concrete driver code.
- The locked FIND_GREEN slice in DEC-007 is not part of this bootstrap and must not be implemented early.

## Objective

Create a minimal Python software-engineering skeleton for Wonder Quest that runs and can be tested on a PC without ESP32 hardware, ROROLEE, the official cloud Agent, TiDB, camera, or audio dependencies.

## Required deliverables

1. A minimal FastAPI application.
2. Exactly one application endpoint for this task: `GET /health`.
3. A configuration system that reads environment variables and has safe development defaults.
4. A committed `.env.example` containing non-secret example settings only.
5. Basic standard-library logging initialized from configuration.
6. Pytest configuration and automated tests for the health endpoint and configuration behavior that is implemented.
7. Importable `providers/` and `repositories/` package boundaries with no concrete external integrations or domain contracts.
8. A `simulator/` placeholder only; no simulator behavior or executable simulator.
9. A `firmware/` placeholder only; no firmware project or hardware code.
10. A root `README.md` with Windows PowerShell local setup, test, and launch commands.
11. An `IMPLEMENTATION_REPORT.md` written after implementation, listing files changed, design choices, tests run with actual results, and explicit confirmation that every forbidden area below was not implemented.

## Required project shape

The exact internal module names may remain minimal, but the resulting tree must make these boundaries obvious:

```text
backend/
  main.py
  providers/
  repositories/
simulator/
firmware/
tests/
.env.example
pyproject.toml
README.md
IMPLEMENTATION_REPORT.md
```

Additional small bootstrap files such as `__init__.py`, `.gitignore`, configuration, and logging modules are allowed. Do not add speculative application layers for later tasks.

## Configuration baseline

Only generic application settings are allowed in TASK-001. Use these names unless a verified tooling constraint requires a documented alternative:

- `WONDER_QUEST_APP_NAME`
- `WONDER_QUEST_ENVIRONMENT`
- `WONDER_QUEST_LOG_LEVEL`

Do not add TiDB credentials, model/provider keys, ROROLEE settings, hardware settings, media paths, or future-task feature flags.

## Health contract

`GET /health` must:

- return HTTP 200;
- return deterministic JSON suitable for a smoke test;
- perform no external I/O;
- disclose no secrets or machine-specific information;
- not probe TiDB, AI providers, ROROLEE, cameras, audio devices, or firmware.

## Explicitly forbidden scope

Do not implement, stub business behavior for, or add dependencies dedicated to any of the following:

- Quest Engine or quest state transitions
- FIND_GREEN or any other Quest
- Quest Schema or Safety Validator
- HSV, Vision, image upload, image processing, or camera access
- LLM, Agent, Agent Adapter, Mock Agent, prompts, or model SDKs
- TiDB connectivity, migrations, ORM models, or business tables
- World Engine, world state, rewards, memories, or adaptation
- Device Simulator or Fake Device behavior
- ROROLEE or `agent_link`
- ESP-IDF, board definitions, firmware transport, Camera, Audio, GPIO, BLE, or serial drivers
- APIs other than `GET /health`

Directory/package placeholders must not contain invented future interfaces. Those contracts belong to later locked tasks.

## Dependency constraints

Keep runtime dependencies limited to what the minimal FastAPI application and configuration system require. Keep test dependencies limited to pytest and the HTTP test client needed by FastAPI. Do not install or import vendor SDKs, databases, ORMs, computer-vision libraries, LLM libraries, or hardware libraries.

## Acceptance criteria

TASK-001 is accepted only when all of the following are true:

1. A clean local environment can install the project from the instructions in `README.md`.
2. The documented launch command starts the FastAPI app on a PC.
3. `GET /health` returns HTTP 200 and the documented deterministic JSON.
4. The full pytest suite passes.
5. Importing the application does not require network access, credentials, external services, hardware, or ROROLEE.
6. `providers/`, `repositories/`, `simulator/`, and `firmware/` remain boundary/placeholders only.
7. A source review finds none of the explicitly forbidden scope.
8. `IMPLEMENTATION_REPORT.md` is present, factual, and matches the code and actual test output.

## Stop conditions

Stop implementation and report instead of guessing if:

- a required choice would contradict `DECISIONS.md`;
- the implementation would require a concrete official/hardware behavior that cannot be tested;
- passing tests would require implementing any later task;
- credentials or external services appear necessary for the health check or imports.

Do not begin TASK-002 after finishing this task. TASK-001 requires independent code review and acceptance first.
