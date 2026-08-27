# Wonder Quest

This repository contains the TASK-001 PC-first bootstrap and the TASK-002 strict domain contracts. The FastAPI application still exposes only one dependency-free health endpoint.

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
