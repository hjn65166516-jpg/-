# TASK-001 — Project Bootstrap（任务卡）

- **状态**：LOCKED（2026-08-27 老板确认启动，与 DECISIONS.md 时间线一致）｜完成后移入 `ai-workflow/archive/`
- **实现**：Codex CLI ｜ **审查**：DeepSeek 独立审查（P0/P1/P2）｜ **验收**：Codex 总指挥 ACCEPT / REWORK
- **前置**：无（本项目第一个任务）

## 一、任务树（全局锁定，本卡只做 TASK-001）

```
001 → 002 → 003 → 004 → 005 → 006 → 007 ◄── 003 的输出
                                        ↓
                                      008
```

一次只执行一个：完成 → 测试 → DeepSeek 审查 → Codex 总指挥验收 → 下一任务。**未经验收不得进入 TASK-002。**

## 二、现实约束（与 DECISIONS.md 一致）

- ESP32-S3 实板尚未获得；ROROLEE App 无法测试；官方 Cloud AI Agent 无法测试。
- 本阶段 PC-first + Adapter + Mock；禁止实现具体硬件/ROROLEE/官方 Agent 驱动。
- 第一条 Vertical Slice 锁定 FIND_GREEN；LLM 不拥有核心状态机；所有 Quest 经 Schema + Safety；TiDB 是 World 长期 Source of Truth。

## 三、TASK-001 目标

建立一个**不依赖 ESP32、ROROLEE、官方 Agent** 即可独立运行和测试的 Wonder Quest 软件工程骨架。本任务只做基础设施，不实现任何产品业务。

## 四、建议项目结构（落地到 D:\黑客松）

```
├── docs/
├── ai-workflow/
│   ├── current/          ← 本任务卡在此
│   └── archive/
├── backend/
│   ├── app/
│   │   ├── api/          # FastAPI 路由
│   │   ├── domain/       # 领域模型（TASK-002 起充实）
│   │   ├── game/         # Quest Engine（TASK-004，本任务只建目录）
│   │   ├── safety/       # Safety（TASK-005，本任务只建目录）
│   │   ├── providers/    # 抽象接口（本任务：agent/ vision/ device 占位）
│   │   ├── repositories/ # Repository 接口占位（TASK-003 接 TiDB）
│   │   └── schemas/      # Pydantic Schema（TASK-002 起）
│   └── tests/
├── simulator/            # 占位目录（TASK-007），本任务不写逻辑
├── firmware/             # 仅占位 + README.md，禁止任何硬件驱动
├── DECISIONS.md
├── .env.example
├── .gitignore
└── README.md
```

## 五、实现范围（必须做）

1. **FastAPI 最小应用**
   - `GET /health` → HTTP 200，body 精确为：
     ```json
     { "status": "ok", "service": "wonder-quest" }
     ```
2. **配置系统**：仅环境变量，禁止任何 API Key / TiDB Password / Host / Secret 硬编码。
   - 提供 `.env.example`，允许项：`APP_ENV`、`LOG_LEVEL`、`TIDB_HOST`、`TIDB_PORT`、`TIDB_USER`、`TIDB_PASSWORD`、`TIDB_DATABASE`（TASK-001 暂不使用 TiDB，但配置项预留）。
3. **Provider Interface 占位**：`providers/` 下 agent / vision / device 三个抽象边界。
   - 允许：Interface / Abstract / Mock / Fake 占位。
   - 禁止：`RoroleeOfficialClient`、`ESP32ConcreteDriver`、`AgentLinkConcreteTransport` 等任何绑定未来官方行为的实现。
4. **Repository Interface 占位**：`repositories/` 只放抽象边界。
   - Domain 层不得出现 `mysql.connect(...)` 等数据库细节；Quest Engine 只依赖 Repository 接口（后续 TASK-003 落 TiDB 实现）。
5. **pytest**：`backend/tests/test_health.py`，覆盖 `/health` → 200 且 `body.status == "ok"`。
6. **Logging**：至少输出 timestamp / level / service / request_id / message；后续扩展 quest_id / event_id / latency / provider。
   - 说明：request_id 需要请求中间件生成，**属本任务基础设施范围**（即使只有 /health），否则 logging 要求无法达成。

## 六、禁止项（实现者不得触碰，即使「顺便做了很方便」）

Quest Engine、FIND_GREEN、HSV、OpenCV、Vision AI、LLM、TiDB 建表、World Engine、Safety Validator、Device Simulator 逻辑、ROROLEE、agent_link、ESP-IDF、ESP32 固件、Camera、Voice、UI、TASK-002 及以后任何功能。

- `simulator/`、`firmware/`、`game/`、`safety/`：**允许建目录/占位 README，禁止写业务逻辑**。
- 判定原则：能跑通业务闭环的代码一律禁止；纯抽象边界与配置允许。

## 七、验收标准（全部满足才算完成）

- AC-001 FastAPI 可正常启动
- AC-002 `GET /health` → HTTP 200
- AC-003 pytest 全部通过（且**在无 .env 环境下可运行**，测试不得依赖密钥）
- AC-004 无明文 Secret / API Key
- AC-005 Domain 不依赖 ESP32 / ROROLEE / Agent SDK
- AC-006 Provider / Repository 只有抽象边界或占位
- AC-007 README 写明本地启动方式（含依赖安装、uvicorn 启动、测试命令）
- AC-008 未实现 TASK-002 以后任何功能

任一项不满足 → 不完成，交 DeepSeek 审查后 REWORK。

## 八、DeepSeek 独立审查重点（Codex CLI 完成后执行）

1. **偷跑**：是否实现/半实现后续任务功能（哪怕注释里写了一半）。
2. **耦合未来官方接口**：是否有任何代码直接耦合 ROROLEE / agent_link / 官方 Agent 的未来接口形态。
3. **硬编码 Secret**：密钥、Host、凭据是否落入代码或提交物。
4. **架构漂移**：是否偏离本卡结构与边界（Domain 碰数据库、Engine 碰网络等）。
5. 逐条核对 AC-001~008。
6. 审查产出 P0/P1/P2 报告 → Codex 总指挥 ACCEPT / REWORK。

## 九、交付物（Codex CLI 完成时）

1. 上述目录结构与代码
2. `pytest` 全绿
3. `IMPLEMENTATION_REPORT.md`（最小模板：改动清单 / 测试结果 / 范围外声明 / 与任务卡的偏差 / 环境依赖说明）

## 十、审查补充要求（DeepSeek 2026-08-27 记录，供实现参考）

- 建议 `pyproject.toml` 锁定 Python 3.11/3.12 与依赖（fastapi、uvicorn、pydantic-settings、pytest、httpx——TestClient 依赖 httpx）。
- 配置建议用 `pydantic-settings`（BaseSettings），`APP_ENV` 限定枚举 `dev/test/prod`，测试用 `test` 隔离。
- `.env.example` 建议顺带预留 `TIDB_SSL_MODE` / `TIDB_SSL_CA`（TiDB Serverless 强制 TLS，TASK-003 需要，现在加占位可避免日后改配置系统）。
- 以上为建议项（P2），不满足不阻塞验收；阻塞项只有 AC-001~008。
