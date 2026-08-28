# TASK-007 Phase 1 PC Bridge (DEV/DEMO, DEC-015)

`wq_bridge/` implements the `wq-demo-jsonl/1` contract shared with
`firmware/task007_fast_demo`:

- `protocol.py` — deterministic closed-allowlist validation (ActionGuard
  mirror), fail-closed; no LLM/free-form text is ever parsed as a command.
- `serial_link.py` — pyserial JSONL link to the ESP32-S3 USB Serial/JTAG
  console (runtime dependency: `pip install pyserial`).
- `phase1_demo.py` — one-shot happy-path driver.
- `phase1_acceptance.py` — AC-P1-01..09 acceptance script for a freshly
  reset board.

Run unit tests from the repo root: `python -m pytest tests/bridge -q`.
