/* Bounded, allocation-free JSONL protocol output for TASK-007 Fast Demo. */
#pragma once

#include <stdarg.h>
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

/* Includes the terminating newline, excludes any C NUL terminator. */
#define WQ_JSONL_MAX_RECORD_BYTES 512

/*
 * A sink may accept fewer bytes than requested. It returns the number
 * accepted, or <= 0 on failure. wq_jsonl_emit() loops until the complete
 * bounded record, including exactly one trailing newline, is accepted.
 */
typedef ptrdiff_t (*wq_jsonl_sink_t)(const uint8_t *data, size_t len,
                                    void *context);

bool wq_jsonl_vemit(wq_jsonl_sink_t sink, void *context,
                    const char *format, va_list args);
bool wq_jsonl_emit(wq_jsonl_sink_t sink, void *context,
                   const char *format, ...);

/* Exact bounded READY record used only for a valid GET_READY command. */
bool wq_jsonl_emit_ready(wq_jsonl_sink_t sink, void *context,
                         bool lcd_ok, bool button_ok, bool camera_ok,
                         bool quest_active, uint32_t start_count);
