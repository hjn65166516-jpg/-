#include "jsonl_writer.h"

#include <stdio.h>

#include "protocol.h"

bool wq_jsonl_vemit(wq_jsonl_sink_t sink, void *context,
                    const char *format, va_list args)
{
    if (sink == NULL || format == NULL) {
        return false;
    }

    char record[WQ_JSONL_MAX_RECORD_BYTES];
    const int payload_len = vsnprintf(record, sizeof(record), format, args);
    if (payload_len < 0 || (size_t)payload_len >= sizeof(record)) {
        return false;
    }

    /* Replace the formatter's NUL with the one required JSONL newline. */
    record[payload_len] = '\n';
    const size_t record_len = (size_t)payload_len + 1U;

    size_t written = 0;
    while (written < record_len) {
        const size_t remaining = record_len - written;
        const ptrdiff_t result = sink(
            (const uint8_t *)record + written, remaining, context);
        if (result <= 0 || (size_t)result > remaining) {
            return false;
        }
        written += (size_t)result;
    }
    return true;
}

bool wq_jsonl_emit(wq_jsonl_sink_t sink, void *context,
                   const char *format, ...)
{
    va_list args;
    va_start(args, format);
    const bool ok = wq_jsonl_vemit(sink, context, format, args);
    va_end(args);
    return ok;
}

bool wq_jsonl_emit_ready(wq_jsonl_sink_t sink, void *context,
                         bool lcd_ok, bool button_ok, bool camera_ok,
                         bool quest_active, uint32_t start_count)
{
    if (quest_active) {
        return wq_jsonl_emit(
            sink, context,
            "{\"type\":\"READY\",\"fw\":\"%s\",\"schema\":\"%s\"," 
            "\"lcd\":\"%s\",\"button\":\"%s\",\"camera\":\"%s\"," 
            "\"fsm_state\":\"QUEST_ACTIVE\",\"quest\":\"FIND_GREEN\"," 
            "\"start_count\":%lu}",
            WQ_FW_NAME, WQ_SCHEMA_NAME, lcd_ok ? "ok" : "unavailable",
            button_ok ? "ok" : "unavailable",
            camera_ok ? "ok" : "unavailable",
            (unsigned long)start_count);
    }

    return wq_jsonl_emit(
        sink, context,
        "{\"type\":\"READY\",\"fw\":\"%s\",\"schema\":\"%s\"," 
        "\"lcd\":\"%s\",\"button\":\"%s\",\"camera\":\"%s\"," 
        "\"fsm_state\":\"IDLE\",\"quest\":null,\"start_count\":%lu}",
        WQ_FW_NAME, WQ_SCHEMA_NAME, lcd_ok ? "ok" : "unavailable",
        button_ok ? "ok" : "unavailable",
        camera_ok ? "ok" : "unavailable",
        (unsigned long)start_count);
}
