# TASK-002 — Domain Contract

- **状态**：TASK CARD ONLY — implementation not started; not accepted（2026-08-27）
- **实现**：Codex CLI
- **后续独立审查顺序**：DeepSeek → GLM-5.2 adversarial contract QA → 总指挥 ACCEPT / REWORK
- **前置**：TASK-001 已 ACCEPT
- **停止线**：Codex CLI 完成测试与报告后立即停止；未经验收不得进入 TASK-003
- **唯一任务卡**：本文件是 TASK-002 的唯一执行任务卡，不在项目根目录或其他目录维护第二份

## Baseline / Conflict Ruling

已完整核对以下基线：

1. `Wonder_Quest_PRD_V1.2.docx`
2. `Wonder_Quest_技术架构_V1.3.docx`
3. `DECISIONS.md`
4. TASK-001 当前目录、代码、测试与 `IMPLEMENTATION_REPORT.md`

结论：**TASK-002 与 DECISIONS.md 无阻断冲突，可以实施。**

本任务包含三项经 Owner/Lead 明确批准的 V1.1 基线细化，必须记录而不能静默处理：

- PRD 示例中的 `CAMERA_OR_EDGE` 被拆为 `EvidenceModality` 与 `VerificationMethod`。
- Architecture V1.1 的 6 项 Device Action 白名单增加 `SHOW_VERIFYING`，形成本文锁定的 7 项白名单。
- PRD/Architecture 示例中的 `Q_001` 等自由字符串 ID 不再作为合法 V1 Contract；适用字段使用 UUID。

这些细化不修改或绕过 DEC-001~DEC-010。Safety Validator 仍属于 TASK-005；本任务只完成 Schema/Contract，不得把“Schema 可通过”等同于“Quest 已通过 Safety”。

## Owner / Lead Decisions

1. Quest 必须使用 `quest_type` discriminated union。每种 `QuestType` 有自己的 Target 类型。跨类型 Target 必须被拒绝。

2. 当前 `QuestType` 只锁：
   - `FIND_COLOR`
   - `FIND_OBJECT`
   - `FIND_PROPERTY`
   - `TELL_ME`
   - `TOGETHER`

   环境传感器类 Quest 显式延后 P2。

3. 不再使用 `CAMERA_OR_EDGE` 这种混合枚举。将“输入证据模态”和“验证方法”拆开。

   `EvidenceModality`：
   - `IMAGE`
   - `VOICE`
   - `GUARDIAN_CONFIRM`

   `VerificationMethod`：
   - `LOCAL_COLOR`
   - `CLOUD_VISION`
   - `VOICE_SEMANTIC`
   - `GUARDIAN_CONFIRM`

   FIND_COLOR V1 固定为：
   - evidence = `IMAGE`
   - primary verification = `LOCAL_COLOR`
   - fallback = `CLOUD_VISION`

   对 FIND_COLOR，fallback 不是可选值，也不能为 null。其余四种 Quest 的 modality/method 兼容矩阵本任务不擅自锁定。

4. `VerifyResult.method` 必须使用 `VerificationMethod` Enum，不允许自由字符串。

5. Device Action V1 白名单锁定为 7 个：
   - `SHOW_QUEST`
   - `SHOW_VERIFYING`
   - `SHOW_SUCCESS`
   - `SHOW_HINT`
   - `PLAY_TTS`
   - `LED_STATE`
   - `WORLD_REFRESH`

   不加入：
   - `CAPTURE_IMAGE`
   - `ENTER_LOCAL_MODE`
   - `SHOW_CLARIFY`
   - `SHOW_SKIP`

   `CAPTURE_IMAGE` 属于设备输入/本地行为；`ENTER_LOCAL_MODE` 属于确定性状态转移；后两项延期 P1。

6. `domain/` 是领域契约唯一 Source of Truth。使用 strict Pydantic model（`extra="forbid"`）。

   `schemas/` 不允许重新定义 Quest/Event/Verify/Action。本轮只加入 README，说明未来仅用于 API DTO / transport mapping，并要求直接导入 domain contracts。

7. TASK-001 当前 Python app 未统一位于 `backend/app/`。本任务执行一次纯路径迁移：
   - 将 app、config、logging、providers、repositories 统一到 `backend/app/`；
   - 不同时维护新旧两套可执行/可导入模块；
   - `backend/` 可保留包入口 `__init__.py`，但旧的 `backend/main.py`、`backend/config.py`、`backend/logging_config.py`、`backend/providers/`、`backend/repositories/` 不得与新路径并存；
   - `/health` 的响应、状态码、唯一应用路由、无外部依赖行为保持不变；
   - README 与测试 import/启动命令同步到唯一新路径。

8. request_id middleware 本 TASK 不实现。记录 deferred item：在第一个业务 API 引入时实现。`/health` 当前行为保持不变。

9. `schema_version` 必须有单一常量源。V1 = `"1.0"`。禁止在多个模型中散落重复的版本字面量；所有顶层 Contract 均校验该版本，未知版本拒绝。

10. ID：`event_id` / `quest_id` / `session_id` / `player_id` 使用明确强类型；适用位置使用 `uuid.UUID`，不允许无约束自由字符串。JSON 边界允许合法 UUID 字符串被 Pydantic JSON 解析为 UUID；非法 UUID 必须拒绝。

11. `created_at` 必须 timezone-aware UTC。领域 Contract 直接拒绝 naive datetime，也拒绝非 UTC offset；不得在领域层猜测或默默转换 timezone。

12. evidence 只能保存派生结构化信息。禁止 raw image、base64 image、raw video、raw child audio 进入持久领域事件 payload。

13. `presentation.text` 必填且不得为空白；`reward` 必填；`difficulty` 范围为 1..5（含边界）。

14. TASK-002 仍然只定义 Contract。禁止实现：Quest Engine、Safety Validator、TiDB、World Engine、HSV/OpenCV、Vision API、Simulator、Agent、ROROLEE、ESP32、agent_link、硬件驱动。

## Implementation Scope

实现位置：`backend/app/domain/`。建议按职责拆分，但不要为了文件数量制造空抽象：

```text
backend/app/
├── main.py
├── config.py
├── logging_config.py
├── providers/
├── repositories/
├── domain/
│   ├── __init__.py
│   ├── base.py
│   ├── constants.py
│   ├── enums.py
│   ├── quest.py
│   ├── evidence.py
│   ├── verify.py
│   ├── event.py
│   └── action.py
└── schemas/
    └── README.md
```

允许根据内聚性合并上述 domain 文件；不允许把领域模型复制到 `schemas/`。

### Strict model baseline

- 所有 domain Pydantic models（含嵌套 Target、Presentation、Reward、payload）继承同一个 strict base，至少配置 `ConfigDict(strict=True, extra="forbid")`。
- 生产代码直接 import Pydantic，因此 `pydantic>=2,<3` 必须列为直接 runtime dependency，不能只依赖 FastAPI 的传递依赖。
- 合法 JSON 通过 Pydantic JSON validation 入口解析；不得为了让 Python dict 中的字符串自动转 Enum/UUID 而关闭 strict mode。
- 不实现网络、数据库、文件 I/O、API route 或运行时 validator service。这里的“Validator”仅指 Pydantic 模型校验。

### Quest contract

Quest 是以 `quest_type` 为 discriminator 的闭合联合，至少包含：

| Quest variant | discriminator | target type | target 最小字段 |
|---|---|---|---|
| `FindColorQuest` | `FIND_COLOR` | `ColorTarget` | `color` |
| `FindObjectQuest` | `FIND_OBJECT` | `ObjectTarget` | `category` |
| `FindPropertyQuest` | `FIND_PROPERTY` | `PropertyTarget` | `property` |
| `TellMeQuest` | `TELL_ME` | `TellMeTarget` | `topic` |
| `TogetherQuest` | `TOGETHER` | `TogetherTarget` | `activity` |

Target 文本字段必须是有合理上限的非空字符串；每个 Target 自身也必须 `extra="forbid"`。

Quest 公共字段至少包含：

- `schema_version`
- `quest_id`
- `quest_type`
- 对应的 `target`
- evidence requirement（包含 `modality`）
- verification plan（包含 `primary` 与 `fallback`）
- `difficulty`
- `presentation`
- `reward`

PRD 中的 `environment` 与 `interaction` 应保留为 Contract 字段；不要在本任务擅自发明新的 environment 枚举。`interaction` 只允许 `SOLO` / `TOGETHER`。

FIND_COLOR 必须在类型/模型层强制固定 IMAGE + LOCAL_COLOR + CLOUD_VISION；不能只靠测试 fixture 恰好使用这些值。

### Derived evidence contract

必须使用闭合、可判别的派生 evidence models，禁止 `dict[str, Any]`、任意 JSON blob 或 bytes 字段作为逃生口。最小形状：

- IMAGE 派生 evidence：只允许结构化 label/color observation/confidence 类字段；不得有 image、base64、video、audio、blob、bytes、uri/path 等原始媒体承载字段。
- VOICE 派生 evidence：只允许 semantic labels / confidence 等派生字段；不得有 raw audio、audio bytes/base64 或原始儿童录音字段。
- GUARDIAN_CONFIRM 派生 evidence：只允许结构化确认结果。

`QuestEvent.payload` 必须是闭合 Pydantic model，并仅通过 typed evidence 字段引用上述派生结构；不得使用通用字典。原始媒体测试应因 schema surface 不存在且 `extra="forbid"` 而确定性失败，不做脆弱的 base64 内容嗅探。

### VerifyResult contract

至少包含：

- `schema_version`
- `quest_id`
- status Enum：`SUCCESS` / `FAIL` / `UNCERTAIN`
- `method: VerificationMethod`
- `confidence`：null 或 0..1 的 strict finite number
- typed derived evidence

不允许 method 自由字符串、confidence 字符串数值、NaN 或 Infinity。

### QuestEvent contract

至少包含：

- `schema_version`
- `event_id: UUID`
- `quest_id: UUID`
- `session_id: UUID`
- `player_id: UUID`
- `type: EventType`
- `payload: EventPayload`（闭合且无原始媒体）
- `created_at`（timezone-aware UTC）

EventType 只采用 PRD/Architecture 已出现且当前 Contract 需要的事件语义；不得实现事件处理、状态转移、幂等写入或持久化。

### DeviceAction contract

至少包含 `schema_version`、强类型 `action_id`、`type: DeviceActionType` 与闭合的语义 payload。`DeviceActionType` 只能是 Owner/Lead 决策中的 7 个值。不得包含 GPIO、Camera、BLE、transport、ESP32 或 ROROLEE 指令。

## Canonical FIND_GREEN Fixture

新增 `tests/fixtures/find_green.json`。`FIND_GREEN` 是 fixture/scenario 名，不是第六种 QuestType。fixture 必须是合法的 `FIND_COLOR` Quest，并包含：

- `schema_version = "1.0"`
- 合法 UUID `quest_id`
- `quest_type = "FIND_COLOR"`
- `ColorTarget(color="green")`
- evidence modality `IMAGE`
- primary `LOCAL_COLOR`
- fallback `CLOUD_VISION`
- difficulty 1..5
- 非空 `presentation.text`
- 必填 reward

该 fixture 供后续 TASK-004 / TASK-006 / TASK-007 复用，但本任务不得实现这些后续功能。

## Required Contract Tests

新增 contract tests，至少覆盖：

1. `FIND_OBJECT + ColorTarget` → reject
2. `FIND_COLOR + ObjectTarget` → reject
3. event/verify evidence 中的 `raw_image` → reject
4. event/verify evidence 中的 base64 image 字段 → reject
5. event/verify evidence 中的 raw video 字段 → reject
6. event/verify evidence 中的 raw child audio 字段 → reject
7. naive datetime → reject
8. timezone-aware 但非 UTC datetime → reject
9. invalid UUID（覆盖 event_id / quest_id / session_id / player_id 的适用模型）→ reject
10. valid FIND_GREEN canonical fixture → pass
11. 未知 QuestType → reject
12. 未知 Device Action 及四个明确排除项 → reject
13. schema_version != `"1.0"` → reject
14. difficulty 0/6、缺失 reward、缺失或空白 presentation.text → reject
15. domain 顶层与嵌套模型未知字段 → reject
16. confidence 越界、字符串数值、NaN、Infinity → reject
17. TASK-001 `/health` 回归测试全部保持通过，应用仍只有 `GET /health`

测试必须同时证明合法输入可接受，不能只测试拒绝路径。Contract tests 不得连接网络、数据库、摄像头或外部服务。

## GLM-5.2 Adversarial QA Handoff（本轮只记录，不执行）

- Codex CLI 不创建或填充 `tests/fixtures/adversarial/` 语料；该目录由后续 GLM-5.2 独立 QA 阶段产出。
- GLM-5.2 输出持久测试语料至 `tests/fixtures/adversarial/`。
- 每个 fixture 带明确的 `expected_accept` / `expected_reject` 预期。
- false positive 与 false negative 都算缺陷。
- GLM-5.2 不修改生产代码。

## Deferred Items

- request_id middleware：第一个业务 API 引入时实现。
- `SHOW_CLARIFY` / `SHOW_SKIP`：P1。
- `CAPTURE_IMAGE`：设备输入/本地行为，不进入 DeviceAction。
- `ENTER_LOCAL_MODE`：确定性状态转移，不进入 DeviceAction。
- 环境传感器类 Quest：P2。
- API DTO / transport mapping：出现真实业务 API 时放入 `schemas/`。
- 其余 QuestType 的 evidence/verification 兼容矩阵：另行裁决，不在本任务猜测。

## Forbidden Scope

不得实现或占位实现以下任何行为：

- Quest Engine、状态机、Quest Generator、FIND_GREEN 执行逻辑
- Safety Validator 或安全规则执行
- TiDB、ORM、migration、repository persistence、业务表
- World Engine、World 状态更新
- HSV、OpenCV、Vision API、图像处理
- Device Simulator、Fake Device 行为
- Agent、LLM、prompt、Mock Agent
- ROROLEE、agent_link
- ESP32、ESP-IDF、Camera、Audio、GPIO、BLE、Serial、硬件驱动
- 任何新的 FastAPI 业务 endpoint 或 request_id middleware

## Acceptance Criteria

- AC-201：本文 14 条 Owner/Lead Decisions 均在代码与测试中得到对应约束。
- AC-202：Quest 是 `quest_type` discriminated union，五种 QuestType 各自拥有 Target。
- AC-203：FIND_COLOR 在模型层固定 IMAGE / LOCAL_COLOR / CLOUD_VISION。
- AC-204：`VerifyResult.method` 与 Device Action 使用锁定 Enum；未知值拒绝。
- AC-205：所有 domain models 严格且 `extra="forbid"`，嵌套层同样生效。
- AC-206：schema version 单源，V1 仅接受 `"1.0"`。
- AC-207：ID 使用 UUID；`created_at` 只接受 timezone-aware UTC。
- AC-208：persistent event payload 不存在任意 JSON/raw media 逃生口。
- AC-209：FIND_GREEN canonical fixture 通过；全部 Required Contract Tests 通过。
- AC-210：TASK-001 `/health` 行为、唯一路由、配置与 logging 基线无回归。
- AC-211：`schemas/` 不重新定义领域模型；domain 不依赖 FastAPI、TiDB、OpenCV、Agent/ROROLEE/ESP32 SDK。
- AC-212：没有实现 TASK-003 或任何其他禁止范围。

## Codex CLI Deliverables and Stop Rule

Codex CLI 必须：

1. 只实现本文范围。
2. 运行完整 `pytest`。
3. 更新根目录 `IMPLEMENTATION_REPORT.md`，保留 TASK-001 历史记录并新增 TASK-002 章节，至少写明：改动清单、关键 Contract 选择、路径迁移映射、实际测试命令/结果、AC-201~212 自查、范围外声明、已知偏差或风险。
4. 完成后立即停止，不得进入 TASK-003，不得预先生成 GLM adversarial fixtures。
5. 将结果交回总指挥读取代码、测试输出和报告；随后才进入 DeepSeek 独立审查。
