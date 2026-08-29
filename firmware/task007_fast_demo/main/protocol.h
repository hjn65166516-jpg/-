/*
 * TASK-007 Phase 1 — deterministic JSONL Demo protocol (wq-demo-jsonl/1).
 *
 * Pure parsing/validation plus quest FSM. No stdio, no hardware, no LLM
 * text interpretation: the closed allowlist contains GET_READY and
 * START_FIND_GREEN. GET_READY is diagnostic only; START_FIND_GREEN has a
 * bounded request_id.
 */
#pragma once

#include <stdbool.h>
#include <stddef.h>

/* Maximum accepted command line length in bytes, excluding the newline. */
#define WQ_MAX_LINE_BYTES 256

/* request_id: 1..64 printable ASCII chars, excluding space, '"' and '\\'. */
#define WQ_REQUEST_ID_MAX_LEN 64

/* Bounded READY identity retained under the wq-demo-jsonl/1 contract. */
#define WQ_FW_NAME     "task007-p2b"
#define WQ_SCHEMA_NAME "wq-demo-jsonl/1"

typedef enum {
    WQ_PARSE_OK = 0,
    WQ_PARSE_MALFORMED_JSON,
    WQ_PARSE_UNKNOWN_TYPE,
    WQ_PARSE_BAD_REQUEST_ID,
} wq_parse_status_t;

typedef enum {
    WQ_CMD_NONE = 0,
    WQ_CMD_GET_READY,
    WQ_CMD_START_FIND_GREEN,
} wq_cmd_type_t;

typedef struct {
    wq_cmd_type_t cmd;
    char request_id[WQ_REQUEST_ID_MAX_LEN + 1];
} wq_command_t;

/*
 * Strictly parse one JSONL command line.
 *
 * Closed schemas:
 *   GET_READY: exactly {"type":"GET_READY"}
 *   START_FIND_GREEN: exactly the members "type" and "request_id"
 * Unknown members, missing members, wrong types, unknown command types,
 * and out-of-bounds request_id values are all rejected.
 * `line` must be NUL-terminated; `len` is strlen(line).
 */
wq_parse_status_t wq_parse_command(const char *line, size_t len,
                                   wq_command_t *out);

typedef enum {
    WQ_FSM_IDLE = 0,
    WQ_FSM_QUEST_ACTIVE,
} wq_fsm_state_t;

typedef enum {
    WQ_START_ACCEPTED = 0, /* new quest started (state becomes ACTIVE) */
    WQ_START_REPLAY,       /* same request_id while active: idempotent,
                              no state change, no second execution */
    WQ_START_BUSY,         /* different request_id while active */
} wq_start_decision_t;

/*
 * Deterministic quest-start decision. Only WQ_START_ACCEPTED mutates state
 * or counts as an execution; REPLAY repeats the prior response bytes and
 * BUSY rejects without side effects.
 */
wq_start_decision_t wq_fsm_begin_quest(wq_fsm_state_t *state,
                                       char active_request_id[WQ_REQUEST_ID_MAX_LEN + 1],
                                       const char *request_id);
