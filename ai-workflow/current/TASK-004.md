# TASK-004 — FIND_GREEN Application Orchestration

- **Status:** TASK CARD READY — final implementation approval pending
- **Architecture baseline:** commit `97c482a`, tag `wonder-quest-v1.3-architecture`
- **Domain baseline:** commit `b7ab567`, tag `wonder-quest-task-002-accepted`
- **Application Ports baseline:** commit `b94e4a3`, tag `wonder-quest-task-003-accepted`
- **Stop line:** complete only the approved orchestration, tests, validation, and implementation report; do not start later tasks or integrations

## Goal

Implement the first PC-side application-layer vertical slice using the accepted
Domain contracts and Application Ports. The task proves one deterministic
FIND_GREEN verification, reward, World-update, and DeviceAction sequence without
requiring real hardware, Agent Stack, ROROLEE, agent_link, or TiDB runtime.

Determinism in this task means identical semantic inputs and Port results produce
the same ordered Port calls, Domain event types, DeviceAction types, and reward
count. Generated UUIDs and timezone-aware UTC timestamps are not required to be
byte-for-byte identical between executions.

## Owner / Lead Decisions

### Static safe allowlist

For TASK-004 only, the Owner approves one static safe publishing boundary:

- `quest_type == FIND_COLOR`;
- `target.color == "green"` exactly;
- presentation content already satisfies the accepted Domain schema.

Only a Quest inside this boundary may be published. Every other
`QuestProviderPort` result must be rejected before any `SHOW_QUEST` DeviceAction
is sent.

This narrow allowlist is not a general Safety implementation, a reusable Safety
authority, or permission to publish other Quest candidates. Do not create a
safety token, safety boolean, safety metadata, Safety Port, or Safety service.

### Success presentation

The application-layer constant for the canonical success action is exactly:

```text
你找到绿色啦！
```

Do not add this value to Domain, change the Quest schema, build a generic
presentation system, or infer success text from a provider or LLM.

### Quest lifecycle events

TASK-004 does not append `QUEST_STARTED` or `QUEST_COMPLETED`. It intentionally
validates only the deterministic verification, reward, and World-update slice.
Full Quest lifecycle orchestration is deferred.

### Authority boundary

`VerifierPort` owns the verification result. Application orchestration must not
re-evaluate whether green was detected.

Application orchestration owns:

- mapping `VerifyResult.status` to the approved Domain events;
- reward issuance;
- World-update issuance;
- event ordering;
- DeviceAction ordering.

`AgentStackPort` is not required, constructed, injected, or called.

### Partial-commit semantics

`VERIFY_SUCCESS` and `WORLD_UPDATED` are appended sequentially and are not
atomic. TASK-004 does not claim transactions, compensation, retry safety, or
cross-call idempotency. One orchestration invocation may issue at most one
`ADD_TREE`; invoking the use case again is a new execution and is not deduplicated
by this task.

### Dependency-test maintenance waiver

The Owner grants a narrow governance/test-maintenance waiver for
`tests/application/ports/test_dependency_direction.py`. Its TASK-003
Phase-1-only assertion that Application may contain Ports and nothing else must
be replaced with a closed TASK-004 allowlist.

The maintained test must prove that the accepted TASK-003 Port file set remains
exactly unchanged and that the only additional Application production files
permitted are:

- `backend/app/application/use_cases/__init__.py`;
- `backend/app/application/use_cases/find_green.py`.

The test must continue rejecting every unexpected Application production file,
including adapters, infrastructure, other services or use cases, repositories,
connectors, device/runtime integrations, Agent Stack clients, and DI containers.
It must not be deleted, skipped, broadly weakened, or worked around. This waiver
does not expand production scope and authorizes no other existing-test change.

## Scope

Allowed:

- one canonical FIND_GREEN application service/use case;
- the accepted `QuestProviderPort`, `DeviceTransport`, `VerifierPort`, and
  `WorldRepositoryPort`;
- accepted Domain `Quest`, `ColorEvidence`, `VerifyResult`, `QuestEvent`,
  `DeviceAction`, and `WorldEvent` contracts;
- standard-library UUID generation and timezone-aware UTC timestamps required by
  existing Domain contracts;
- minimal deterministic test doubles located only under tests;
- happy-path, non-success, ordering, exception, dependency, and scope tests.

Immutable:

- `backend/app/domain/**`;
- `backend/app/application/ports/**`.

If either accepted boundary proves insufficient, stop and report the exact
deficiency. Do not silently expand it.

## Application service design

Use one stateless `FindGreenApplicationService` with two explicit commands so
the Quest presentation and later evidence submission remain separate without
inventing a device-input envelope or an in-memory FSM.

### Present the Quest

```python
async def present_quest(
    history: Sequence[QuestEvent],
) -> FindColorQuest
```

Required behavior:

1. Call `QuestProviderPort.provide_quest(history)` once.
2. Apply only the Owner-approved static FIND_GREEN allowlist.
3. Reject an out-of-bound Quest before any DeviceAction is sent.
4. Create and send exactly one `SHOW_QUEST` whose text is
   `quest.presentation.text`.
5. Return the accepted `FindColorQuest`.

Do not append `QUEST_STARTED` or create any lifecycle state.

### Verify derived evidence

```python
async def verify_evidence(
    quest: FindColorQuest,
    evidence: ColorEvidence,
    *,
    session_id: UUID,
    player_id: UUID,
) -> VerifyResult
```

Required behavior:

1. Call `VerifierPort.verify(quest, evidence)` once.
2. Require `VerifyResult.quest_id == quest.quest_id`; reject a mismatched Port
   result before reward or World side effects.
3. This slice accepts the deterministic `LOCAL_COLOR` method only; reject other
   methods as outside TASK-004 before reward or World side effects.
4. Do not compare `observed_color` with the target or otherwise recalculate the
   verification result.
5. Map the returned status using the fixed branches below.

#### SUCCESS branch

Await each operation before starting the next:

```text
VerifierPort.verify
→ WorldRepositoryPort.append_event(VERIFY_SUCCESS)
→ WorldRepositoryPort.append_event(WORLD_UPDATED, ADD_TREE)
→ DeviceTransport.send_action(SHOW_SUCCESS, "你找到绿色啦！")
→ DeviceTransport.send_action(WORLD_REFRESH)
```

The `VERIFY_SUCCESS` payload uses `VerifyResult.evidence`. The World event uses
the accepted Quest reward, whose V1 value is `ADD_TREE`.

#### UNCERTAIN branch

```text
VerifierPort.verify
→ WorldRepositoryPort.append_event(VERIFY_UNCERTAIN)
→ return VerifyResult
```

Do not issue a reward, World update, `SHOW_SUCCESS`, `WORLD_REFRESH`, or an
invented hint policy.

#### FAIL branch

Return the `VerifyResult` without appending a success/World event or sending a
success/refresh action. Domain has no `VERIFY_FAIL` event, so TASK-004 must not
invent one.

## Ordering, errors, and retries

Ordering is enforced by direct sequential `await` calls. No Port call may be
started concurrently with another side effect in the same branch.

When any Port raises:

- propagate the original exception;
- do not retry automatically;
- do not compensate or roll back;
- do not execute any later operation in the sequence.

Known partial outcomes are reported rather than hidden. For example, failure of
the second append may leave `VERIFY_SUCCESS` persisted without `WORLD_UPDATED`;
failure of a DeviceAction may occur after both events were persisted.

## Test doubles

Test doubles must be minimal recorders or predetermined-result fakes under
`tests/**`. They may model only the four Ports used by this task.

They must not:

- be presented as runtime integrations;
- contain secrets, endpoints, credentials, device IDs, or environment-specific
  configuration;
- emulate Agent Stack, ROROLEE, agent_link, BLE, Serial, database, or other wire
  protocols;
- perform network, device, database, process, or raw-media I/O.

## Planned files

```text
ai-workflow/current/TASK-004.md

backend/app/application/use_cases/
├── __init__.py
└── find_green.py

tests/application/use_cases/
├── __init__.py
├── test_find_green.py
└── test_dependency_direction.py

tests/application/ports/test_dependency_direction.py  # narrow maintenance waiver

IMPLEMENTATION_REPORT.md  # update only after implementation and validation
```

Keep Port fakes local to `test_find_green.py`; do not add a production
test-support package.

## Acceptance Criteria

- **AC-401:** all files and hashes under `backend/app/domain/**` remain unchanged.
- **AC-402:** all files and hashes under `backend/app/application/ports/**` remain unchanged; any genuine deficiency is escalated instead of patched.
- **AC-403:** the use case imports only Python standard-library modules, accepted Domain contracts, and accepted Application Ports; Domain and Ports do not import the use case.
- **AC-404:** only a schema-valid `FIND_COLOR` Quest with exact `target.color == "green"` passes the TASK-004 static allowlist; every other Quest is rejected before `SHOW_QUEST`.
- **AC-405:** the allowlist introduces no safety token, safety boolean, safety metadata, Safety Port, Safety service, or reusable Safety claim.
- **AC-406:** `present_quest` calls `QuestProviderPort` once and sends exactly one `SHOW_QUEST` using `quest.presentation.text`.
- **AC-407:** the deterministic FIND_GREEN happy path calls `VerifierPort` once and uses its returned status without re-evaluating whether green was detected.
- **AC-408:** successful verification appends exactly one `VERIFY_SUCCESS` before any `WORLD_UPDATED` event.
- **AC-409:** successful verification appends exactly one `WORLD_UPDATED` carrying `ADD_TREE`, strictly after `VERIFY_SUCCESS`.
- **AC-410:** successful verification sends exactly one `SHOW_SUCCESS` with the exact text `你找到绿色啦！`, followed by exactly one `WORLD_REFRESH`, after both event appends complete.
- **AC-411:** a mismatched `VerifyResult.quest_id` or a non-`LOCAL_COLOR` result is rejected before reward, World, or success DeviceAction side effects.
- **AC-412:** `UNCERTAIN` appends exactly one `VERIFY_UNCERTAIN` and issues no reward, `WORLD_UPDATED`, `SHOW_SUCCESS`, or `WORLD_REFRESH`.
- **AC-413:** `FAIL` issues no success event, reward, World update, `SHOW_SUCCESS`, or `WORLD_REFRESH`, and no new failure event is invented.
- **AC-414:** one `verify_evidence` invocation can emit `ADD_TREE` at most once; tests and reporting do not misrepresent this as cross-call idempotency.
- **AC-415:** tests prove the exact happy-path order: verify, `VERIFY_SUCCESS`, `WORLD_UPDATED`, `SHOW_SUCCESS`, `WORLD_REFRESH`.
- **AC-416:** every tested Port exception stops the sequence, propagates without automatic retry, and prevents all later calls; no atomicity or compensation claim is made.
- **AC-417:** neither `QUEST_STARTED` nor `QUEST_COMPLETED` is appended or otherwise implemented.
- **AC-418:** `AgentStackPort` is not imported, constructed, injected, called, or required by the canonical flow.
- **AC-419:** production source and tests perform no real network, device, database, firmware, process, or raw-media I/O and import no concrete infrastructure.
- **AC-420:** no raw image, base64 media, video, audio, media URI/path, Agent Stack/ROROLEE protocol fixture, secret, endpoint, credential, or device identifier is added.
- **AC-421:** no FastAPI business route, production dependency-injection framework, adapter, verifier algorithm, HSV/OpenCV, cloud vision, persistence implementation, firmware, or simulator is added.
- **AC-422:** focused use-case tests and the complete pytest suite pass; dependency-direction audit, secret scan, forbidden-scope scan, compileall, pip check, and `git diff --check` pass.
- **AC-423:** the final implementation report records actual changed files, test/check results, Domain and Port hash comparisons, ordering evidence, non-atomic partial-commit semantics, lack of retry/cross-call idempotency, diff stat, and the stop declaration.

## Forbidden scope

- changes to Domain or accepted Ports;
- general Safety Validator, Safety authority, Safety Port, or Safety metadata;
- real verifier, local HSV/OpenCV, Camera, cloud vision, MOSS, LLM, or image upload;
- Agent Stack adapter/client, HTTP, authentication, headers, NDJSON, or live calls;
- Serial, COM15, BLE, agent_link, ROROLEE, device connector, or runtime transport;
- TiDB, ORM, SQL, schema, transaction, Unit of Work, outbox, or repository adapter;
- firmware, ESP32, GC2145, LCD, Audio, GPIO, or hardware changes;
- multi-Quest FSM, new Quest type, lifecycle orchestration, cross-call idempotency,
  compensation, retries, or production dependency injection;
- FastAPI business routes or middleware;
- TASK-005 or any later task.

## Explicit deferred scope

- reusable Safety validation and authority;
- `QUEST_STARTED` / `QUEST_COMPLETED` lifecycle orchestration;
- FIND_GREEN evidence acquisition and the deterministic LOCAL_COLOR algorithm;
- all other Quest types and multi-Quest state machines;
- UNCERTAIN/FAIL device UX and hint policy;
- cross-call idempotency, replay recovery, event queries, transactions,
  compensation, retry, Unit of Work, and outbox delivery;
- every real infrastructure, cloud, ROROLEE, agent_link, hardware, persistence,
  API, and runtime integration.

## Validation and stop rule

After separate Owner approval to implement:

1. verify the accepted baseline and capture before hashes for Domain and Ports;
2. implement only the planned application use case and tests;
3. run focused and complete pytest plus all required audits and scans;
4. prove Domain and Ports hashes are unchanged;
5. update `IMPLEMENTATION_REPORT.md` only after successful validation;
6. report actual files, AC-401 through AC-423 evidence, status, and diff stat;
7. do not commit, do not start integrations, and do not start a later task;
8. stop for independent review.
