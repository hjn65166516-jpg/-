
# Wonder Quest

## Current technical architecture (V1.3 alignment)

- A — official default: ESP32-S3 -> agent_link -> BLE -> ROROLEE App -> TiDB Agent Stack -> ROROLEE App -> BLE -> ESP32-S3
- B — official advanced: agent_link WiFi -> TiDB Agent Stack -> Wonder Quest Agent (UNVERIFIED)
- C — DEV/TEST only: Serial Bridge / Mock Connector -> Mock Agent Stack

The agent_link -> BLE -> ROROLEE App connection is confirmed. Board A Camera image upload remains UNVERIFIED and requires real-device validation. UAK belongs on the phone/Connector/secure-host layer and never enters ESP32. The LLM does not own the authoritative state machine, rewards, safety, or world updates. FIND_GREEN remains the first Vertical Slice, and raw children's video is not persistently stored.

Current Source of Truth: `DECISIONS.md`, `Wonder_Quest_技术架构_V1.3.docx`, and the V1.3-aligned sections of this README. Historical migration records are not current instructions. DEC-012 grants a narrow freeze waiver for TASK-003 Phase 1 Application Ports only; it does not authorize adapters or runtime integration.

`Wonder_Quest_技术架构_V1.1.docx` is retained read-only as obsolete/retired history.


This repository contains the accepted TASK-001 PC-first bootstrap and the accepted TASK-002 Domain Contract baseline (`b7ab567`, tag `wonder-quest-task-002-accepted`). TASK-002 is immutable during TASK-003 Phase 1. A TASK-003 Ports-only task card exists for Owner review, but implementation requires a separate approval. The FastAPI application still exposes only one dependency-free health endpoint.

TASK-003 Phase 1 may define only `DeviceTransport`, `AgentStackPort`, `QuestProviderPort`, `VerifierPort`, `WorldRepositoryPort`, Agent Stack integration ID wrappers, and their contract/boundary tests. The general migration freeze remains active. Agent Stack Console and the official Projects → Agents → Session → Turn → NDJSON Hello World Gate still block all real Agent Stack adapters and live integration.

## Requirements

- Python 3.11 or newer
- Windows PowerShell

## Local setup

Run these commands from the repository root:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -e ".[test]"
```

The application has safe defaults and does not require a `.env` file. `.env.example` documents the only supported settings. To override them for the current PowerShell session:

```powershell
$env:WONDER_QUEST_APP_NAME = "wonder-quest"
$env:WONDER_QUEST_ENVIRONMENT = "development"
$env:WONDER_QUEST_LOG_LEVEL = "INFO"
```

## Run the tests

```powershell
python -m pytest
```

## Launch the application

```powershell
python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
```

The only application endpoint is `GET /health`. It returns HTTP 200 with:

```json
{"status":"ok","service":"wonder-quest"}
```

PowerShell smoke test:

```powershell
Invoke-RestMethod http://127.0.0.1:8000/health | ConvertTo-Json -Compress
```
=======
# -

