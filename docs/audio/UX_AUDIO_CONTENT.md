# Wonder Quest 中文 UX 文案与固定音频映射

## 1. 范围与原则

- 目标年龄：6–9 岁。
- L1 是真实闭环任务；L2、L3 仅用于等级展示。
- 文案保持短句、具体、温和，使用“看看、试试看、慢慢来、我们一起”等陪伴式表达。
- `UNCERTAIN` 表示当前画面还不能确定，引导孩子自然重试，不作负面评价。
- 语音使用预先录制的固定普通话音频，由 PC Bridge 播放；不接入实时 TTS。
- 不修改 ESP32 音频、相机、LCD 驱动或固件主流程。
- 固件 `VERIFY_RESULT.result=SUCCESS` 仅是诊断结果，不得直接触发 `SUCCESS`、奖励或世界成长。

## 2. 等级展示内容

| 等级 | 名称 | 运行方式 | 中文任务文案 |
| --- | --- | --- | --- |
| L1 | 轻松发现 | 真实闭环 | 附近有没有绿色的东西？我们一起找找看 🌱 |
| L2 | 小小观察 | 展示 | 找一个绿色，而且比手掌大的东西。慢慢找，看看哪里有。 |
| L3 | 探索挑战 | 展示 | 先找到一个绿色的东西，再找一个蓝色的东西。我们一步一步来。 |

## 3. 固定语音脚本

语音风格冻结为：自然、平稳、略慢的普通话；不使用胜负音效、催促语或夸张鼓励。

| Trigger ID | 固定语音脚本 | 建议音频文件 |
| --- | --- | --- |
| `QUEST_L1` | 附近有没有绿色的东西？我们一起找找看。 | `assets/audio/quest_l1.wav` |
| `QUEST_L2` | 找一个绿色，而且比手掌大的东西。慢慢找，看看哪里有。 | `assets/audio/quest_l2.wav` |
| `QUEST_L3` | 先找到一个绿色的东西，再找一个蓝色的东西。我们一步一步来。 | `assets/audio/quest_l3.wav` |
| `CAMERA_READY` | 我准备好啦。找到以后，让我看一看，再按一下按钮。 | `assets/audio/camera_ready.wav` |
| `CAPTURE` | 收到，我们一起来看看。 | `assets/audio/capture.wav` |
| `UNCERTAIN` | 这次还不太确定。没关系，换个角度，再试试看。 | `assets/audio/uncertain.wav` |
| `SUCCESS` | 找到了！你发现绿色啦。 | `assets/audio/success.wav` |
| `WORLD_GROWTH` | 你的发现让小世界长出了一点新绿。 | `assets/audio/world_growth.wav` |

录音稿不朗读屏幕文案中的 `🌱`。

## 4. Trigger / State Map

| Trigger ID | 来源层 | 触发事件与条件 | UI 状态 | 播放规则 |
| --- | --- | --- | --- | --- |
| `QUEST_L1` | PC 任务层 | 选择 L1 | 展示 L1 任务 | 每次任务启动播放一次 |
| `QUEST_L2` | PC 任务层 | 选择 L2 展示 | 展示 L2 任务 | 每次展示启动播放一次 |
| `QUEST_L3` | PC 任务层 | 选择 L3 展示 | 展示 L3 任务 | 每次展示启动播放一次 |
| `CAMERA_READY` | 设备交互层 | 收到 `READY` 且 `camera="ok"` | 相机可用，等待寻找 | 每次设备从未就绪进入就绪时播放一次 |
| `CAPTURE` | 设备交互层 | 收到 `CAPTURE_START` | 正在查看画面 | 按 `count` 去重，每次采集播放一次 |
| `UNCERTAIN` | 固件诊断层 | `VERIFY_RESULT.result="UNCERTAIN"` | 温和提示再次尝试 | 按 `count` 去重；新的采集可再次播放 |
| `SUCCESS` | 权威领域层 | 收到领域事件 `VERIFY_SUCCESS` | 展示成功反馈 | 按领域事件 ID 去重；禁止由固件诊断成功触发 |
| `WORLD_GROWTH` | 权威领域层 | 收到 `WORLD_UPDATED`，且奖励为 `ADD_TREE` | 播放世界成长反馈 | 世界状态更新完成后播放，按领域事件 ID 去重 |

### 明确不映射

- `VERIFY_RESULT.result="SUCCESS"`：只更新 PC 诊断信息，不播放 `SUCCESS` 或 `WORLD_GROWTH`。
- `VERIFY_RESULT.result="FAIL"`：不播放负面评价；本内容包不新增对应语音。
- `CAPTURE_ERROR`、`VERIFY_ERROR`：保留现有技术状态处理；本内容包不新增儿童语音。

## 5. 建议文件结构

```text
docs/audio/
├── UX_AUDIO_CONTENT.md
└── audio_trigger_manifest.json

assets/audio/
├── quest_l1.wav
├── quest_l2.wav
├── quest_l3.wav
├── camera_ready.wav
├── capture.wav
├── uncertain.wav
├── success.wav
└── world_growth.wav
```

`assets/audio/` 当前作为固定录音的目标目录；音频制作不在本次交付范围内。

## 6. PC Bridge 集成约定

1. 启动时读取 `docs/audio/audio_trigger_manifest.json`，以 `id` 建立触发项索引。
2. 从 PC 任务选择、设备事件和权威领域事件三个来源分别生成内部 trigger ID。
3. 先检查 `trigger` 条件，再按 `dedupe_key` 去重，最后从仓库根目录解析 `audio_file`。
4. 音频串行播放；新事件进入队列，不叠加播放。
5. 音频缺失或播放器不可用时，记录日志并继续 UI 流程；不得回退到实时 TTS。
6. L1 可接入真实闭环；L2、L3 保持展示模式，不向固件发送未定义的新任务命令。
7. 固件诊断成功只能等待领域层确认，不得在 Bridge 内提升为 `VERIFY_SUCCESS`、`ADD_TREE` 或 `WORLD_UPDATED`。

## 7. Codex 最终集成说明

- 只在 PC Bridge 新增 manifest 加载、事件适配、去重和固定音频播放逻辑。
- 不修改 `firmware/task007_fast_demo/main/main.c`、camera/LCD 驱动或 ESP32 音频代码。
- 保持设备协议事件原义；不要修改固件协议来承载 UX 音频指令。
- 将 PC 任务等级映射到 `QUEST_L1`、`QUEST_L2`、`QUEST_L3`。
- 将设备 `READY(camera="ok")` 和 `CAPTURE_START` 分别映射到 `CAMERA_READY` 与 `CAPTURE`。
- 仅将 `VERIFY_RESULT.result="UNCERTAIN"` 映射到 `UNCERTAIN`。
- 仅将权威领域事件 `VERIFY_SUCCESS` 映射到 `SUCCESS`，将确认奖励后的 `WORLD_UPDATED + ADD_TREE` 映射到 `WORLD_GROWTH`。
- 为来源过滤、条件匹配、去重、缺失音频和“诊断成功不触发奖励”添加 PC 侧测试。
