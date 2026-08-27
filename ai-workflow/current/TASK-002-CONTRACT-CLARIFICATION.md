# TASK-002 — Owner Contract Clarification

- **状态**：OWNER APPROVED
- **适用范围**：TASK-002 Domain Contract
- **架构影响**：无。本裁决不修改 Wonder Quest V1.3 Runtime Architecture。

## 1. Reward V1

只允许：

```json
{
  "world_event": "ADD_TREE"
}
```

V1 `WorldEvent` enum 仅包含 `ADD_TREE`，不得预埋其他奖励类型。

## 2. DerivedEvidence V1

### ColorEvidence

```json
{
  "kind": "COLOR",
  "observed_color": "green",
  "confidence": 0.95
}
```

- `observed_color`：非空字符串
- `confidence`：`0..1` 的有限浮点数或 `null`

### SemanticEvidence

```json
{
  "kind": "SEMANTIC",
  "labels": ["toy"],
  "confidence": 0.9
}
```

- `labels`：非空列表，元素为非空字符串
- `confidence`：`0..1` 的有限浮点数或 `null`

### GuardianConfirmEvidence

```json
{
  "kind": "GUARDIAN_CONFIRM",
  "confirmed": true
}
```

禁止任何 `image`、`image_url`、`base64`、`video`、`audio`、`audio_url`、`bytes`、`file_path`、`uri`、`raw_media` 或 arbitrary JSON 字段。

## 3. EventPayload V1

- `QUEST_STARTED`：`{quest_id: UUID}`
- `QUEST_COMPLETED`：`{quest_id: UUID}`
- `HINT_REQUESTED`：`{quest_id: UUID}`
- `SKIPPED`：`{quest_id: UUID}`
- `VERIFY_UNCERTAIN`：`{quest_id: UUID, evidence: DerivedEvidence}`
- `VERIFY_SUCCESS`：`{quest_id: UUID, evidence: DerivedEvidence}`
- `WORLD_UPDATED`：`{quest_id: UUID, world_event: ADD_TREE}`

禁止擅自增加 `metadata`、`reason`、`device_id`、`session_id` 等字段。

## 4. DeviceAction V1

- `SHOW_QUEST`：`{text: non-empty string}`
- `SHOW_VERIFYING`：`{text: non-empty string}`
- `SHOW_SUCCESS`：`{text: non-empty string}`
- `SHOW_HINT`：`{text: non-empty string}`
- `PLAY_TTS`：`{text: non-empty string}`
- `LED_STATE`：`{state: IDLE | ACTIVE | SUCCESS | ERROR}`
- `WORLD_REFRESH`：`{}`

不得增加 GPIO、RGB、brightness、blink、COM15、BLE、ROROLEE 等实现字段。

## 5. FIND_COLOR Verification V1

保持现有文档结构：

```json
{
  "primary": "LOCAL_COLOR",
  "fallback": "CLOUD_VISION"
}
```

不得另造 fallback 结构。
