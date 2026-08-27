# TASK-003 Phase 1 — Application Ports Only

- **状态**：TASK CARD ONLY — Owner implementation approval pending
- **治理依据**：DEC-012 limited freeze waiver
- **Architecture baseline**：commit `97c482a`, tag `wonder-quest-v1.3-architecture`
- **Domain baseline**：commit `b7ab567`, tag `wonder-quest-task-002-accepted`
- **停止线**：完成 Ports、测试与 implementation report 后立即停止；不得进入 adapter、runtime 或 hardware integration

## Purpose

Define stable Application-layer outbound Ports without implementing external systems or application orchestration. This phase preserves the accepted TASK-002 Domain Contract and creates dependency seams for later, separately approved adapters.

The migration freeze is not generally lifted. Only the scope in this task card is eligible for implementation after a separate Owner approval.

## Immutable boundary

Nothing under `backend/app/domain/**` may be modified.

Dependency direction is fixed:

```text
Application Ports -> Domain
Domain            -X-> Application Ports
```

Application Ports may import Python standard-library types and accepted Domain contracts. Agent Stack integration types live with the AgentStack Port and must not enter Domain.

## Approved Ports

### DeviceTransport

Phase 1 defines only:

```python
async def send_action(action: DeviceAction) -> None
```

Do not define receive, capture, connection, lifecycle, BLE, Serial, COM15, agent_link, ROROLEE, GPIO, Camera, Audio, or transport-frame contracts. The accepted Domain has no device-input envelope, so Phase 1 must not invent one.

### AgentStackPort

Define only the minimal Project / Agent / Session / Turn abstraction derived from the bundled OpenAPI:

`C:\Users\35265\.agents\skills\agent-stack-developer\references\openapi.yaml`

Required opaque integration ID wrappers:

- `AgentStackProjectId`
- `AgentStackAgentId`
- `AgentStackSessionId`
- `AgentStackTurnId`

Each wrapper owns an opaque string value. It must not inherit from, parse as, convert to, or compare as a Domain UUID.

Minimum Port operations:

- list Project identifiers;
- list Agent identifiers without inventing a Project parameter;
- create a Session for an `AgentStackProjectId` with an optional `AgentStackAgentId`;
- start a text Turn for an `AgentStackProjectId` and `AgentStackSessionId`, yielding an `AgentStackTurnId` at the interface boundary.

OpenAPI facts that constrain the interface:

- Projects are discovered by `GET /api/console/projects`; its response uses `projectId: string`. The bundled operation currently has no `operationId`.
- Agents are listed by `GET /api/agents`; the operation has no Project header and returns `agentId: string`.
- Sessions are created by `POST /api/sessions`; Project selection is required and `agentId` is optional; the response uses `sessionId: string`.
- Text Turns use `POST /api/sessions/{id}/turns`; the response is NDJSON and stream events use string `turnId` / `sessionId` values.

Phase 1 does not implement method/path joining, HTTP, authentication, headers, request/response DTOs, NDJSON parsing, event aggregation, retry, timeout, or live calls. The Port must not claim verified runtime compatibility.

### QuestProviderPort

Define a Protocol that accepts only accepted Domain context types and returns a Domain `Quest` candidate. Returning a `Quest` means schema parsing succeeded; it does not mean Safety passed and does not authorize issuing the Quest.

The initial operation may accept `Sequence[QuestEvent]` as history and return `Quest`. Do not add prompt, model, Agent, Session, transport, or provider-specific fields.

### VerifierPort

Define only the semantic verification boundary:

```python
async def verify(quest: Quest, evidence: DerivedEvidence) -> VerifyResult
```

The Port does not own FSM transitions, reward, Safety, World updates, HSV/OpenCV, Vision API, or fallback execution.

### WorldRepositoryPort

Define only event-persistence semantics:

```python
async def append_event(event: QuestEvent) -> None
```

Implementations must eventually preserve event-id idempotency, but Phase 1 defines no storage behavior. Do not add WorldState, WorldDelta, player aggregate, ORM entity, TiDB table/schema, query, transaction, or persistence implementation.

## Planned files

```text
backend/app/application/
├── __init__.py
└── ports/
    ├── __init__.py
    ├── device_transport.py
    ├── agent_stack.py
    ├── quest_provider.py
    ├── verifier.py
    └── world_repository.py

tests/application/ports/
├── test_port_contracts.py
├── test_dependency_direction.py
└── test_agent_stack_id_isolation.py
```

`IMPLEMENTATION_REPORT.md` may be updated only after implementation and tests complete.

## Required tests

- all five Ports are Protocols and expose only the approved operations;
- DeviceTransport exposes `send_action` only;
- Port signatures use accepted Domain contracts where applicable;
- every Agent Stack ID wrapper is a distinct integration type backed by an opaque string;
- Agent Stack ID wrappers are not UUID subclasses and reject substitution with Domain UUID values;
- `list_agents` does not accept a Project ID;
- Domain imports no Application module;
- Application Ports import no infrastructure, provider SDK, FastAPI, network, database, device, connector, or firmware package;
- the complete TASK-001/TASK-002 test suite remains green;
- a before/after hash manifest proves `backend/app/domain/**` is unchanged.

## Acceptance Criteria

- **AC-301**：TASK-002 Domain files and hashes are unchanged.
- **AC-302**：exactly five approved Port Protocols exist; they contain no adapter behavior or I/O.
- **AC-303**：dependency direction is Application Ports → Domain only.
- **AC-304**：DeviceTransport exposes only `send_action(DeviceAction) -> None` and invents no upstream protocol.
- **AC-305**：four Agent Stack ID wrappers are distinct opaque string integration types and never Domain UUIDs.
- **AC-306**：AgentStackPort operation shape follows the bundled OpenAPI facts recorded above without implementing wire details.
- **AC-307**：QuestProviderPort returns a schema-valid but still untrusted Domain Quest candidate.
- **AC-308**：VerifierPort accepts Quest + DerivedEvidence and returns VerifyResult without owning deterministic authority.
- **AC-309**：WorldRepositoryPort defines event append semantics only and invents no WorldState, WorldDelta, or TiDB schema.
- **AC-310**：no new FastAPI route; `GET /health` remains the only application route.
- **AC-311**：full pytest and all Port/dependency/ID-isolation tests pass.
- **AC-312**：no forbidden-scope source, dependency, configuration, credential, endpoint, or fixture is added.
- **AC-313**：implementation report records actual files, tests, Domain hash comparison, diff stat, secret scan, and stop declaration.

## Forbidden scope

The following remain frozen:

- adapters, mocks, fakes, connectors, or runtime wiring;
- application services or use-case orchestration;
- FIND_GREEN application flow;
- Quest Engine, FSM, reward execution, or Safety implementation;
- Serial, COM15, BLE, agent_link, ROROLEE;
- real Agent Service API HTTP client, authentication, headers, NDJSON parser, or live calls;
- TiDB implementation, ORM, migrations, tables, queries, or transactions;
- firmware, simulator behavior, ESP32, Camera, Audio, GPIO, or hardware drivers;
- new FastAPI routes or request middleware;
- any modification under `backend/app/domain/**`.

## Console / Hello World Gate

The Agent Stack Console, BASE_URL, credentials, and official Projects → Agents → Session → Turn → NDJSON → assistant_message → turn_finished flow remain unverified. That Gate continues to block real adapters, live integration, and any runtime-compatibility claim.

## Deliverables and stop rule

After a separate Owner approval to implement, Codex must:

1. capture hashes for `backend/app/domain/**` before editing;
2. implement only the approved Ports and tests;
3. run complete pytest and dependency/secret/scope scans;
4. prove Domain hashes unchanged;
5. update `IMPLEMENTATION_REPORT.md` only after successful implementation and tests;
6. report `git diff --stat` and actual changed files;
7. stop without commit and wait for independent review.
