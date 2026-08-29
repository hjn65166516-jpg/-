#include <stdbool.h>
#include <stdio.h>
#include <string.h>

#include "jsonl_writer.h"

static int s_failures = 0;

#define CHECK(condition)                                                     \
    do {                                                                     \
        if (!(condition)) {                                                  \
            fprintf(stderr, "FAIL %s:%d: %s\n", __FILE__, __LINE__,         \
                    #condition);                                             \
            s_failures++;                                                    \
        }                                                                    \
    } while (0)

typedef struct {
    char bytes[1024];
    size_t len;
    size_t max_chunk;
    size_t calls;
} capture_sink_t;

static ptrdiff_t capture_sink(const uint8_t *data, size_t len, void *context)
{
    capture_sink_t *capture = (capture_sink_t *)context;
    size_t accepted = len;
    if (capture->max_chunk > 0 && accepted > capture->max_chunk) {
        accepted = capture->max_chunk;
    }
    if (accepted > sizeof(capture->bytes) - capture->len) {
        return -1;
    }
    memcpy(capture->bytes + capture->len, data, accepted);
    capture->len += accepted;
    capture->calls++;
    return (ptrdiff_t)accepted;
}

static const char READY_IDLE_LINE[] =
    "{\"type\":\"READY\",\"fw\":\"task007-p2b\"," 
    "\"schema\":\"wq-demo-jsonl/1\",\"lcd\":\"ok\"," 
    "\"button\":\"ok\",\"camera\":\"ok\"," 
    "\"fsm_state\":\"IDLE\",\"quest\":null,\"start_count\":0}\n";

static const char READY_ACTIVE_LINE[] =
    "{\"type\":\"READY\",\"fw\":\"task007-p2b\"," 
    "\"schema\":\"wq-demo-jsonl/1\",\"lcd\":\"ok\"," 
    "\"button\":\"ok\",\"camera\":\"ok\"," 
    "\"fsm_state\":\"QUEST_ACTIVE\",\"quest\":\"FIND_GREEN\"," 
    "\"start_count\":1}\n";

static void test_one_ready_is_one_complete_jsonl_record(void)
{
    capture_sink_t capture = {.max_chunk = 7};
    CHECK(wq_jsonl_emit_ready(capture_sink, &capture, true, true, true,
                              false, 0));
    CHECK(capture.calls > 1); /* production writer completed short writes */
    CHECK(capture.len == strlen(READY_IDLE_LINE));
    CHECK(memcmp(capture.bytes, READY_IDLE_LINE, capture.len) == 0);
    CHECK(capture.bytes[capture.len - 1] == '\n');
}

static void test_active_ready_has_bounded_quest_state(void)
{
    capture_sink_t capture = {0};
    CHECK(wq_jsonl_emit_ready(capture_sink, &capture, true, true, true,
                              true, 1));
    CHECK(capture.len == strlen(READY_ACTIVE_LINE));
    CHECK(memcmp(capture.bytes, READY_ACTIVE_LINE, capture.len) == 0);
    CHECK(capture.bytes[capture.len - 1] == '\n');
}

static void test_two_ready_responses_are_two_records(void)
{
    capture_sink_t capture = {0};
    CHECK(wq_jsonl_emit_ready(capture_sink, &capture, true, true, true,
                              false, 0));
    CHECK(wq_jsonl_emit_ready(capture_sink, &capture, true, true, true,
                              true, 1));

    const size_t idle_len = strlen(READY_IDLE_LINE);
    const size_t active_len = strlen(READY_ACTIVE_LINE);
    CHECK(capture.len == idle_len + active_len);
    CHECK(memcmp(capture.bytes, READY_IDLE_LINE, idle_len) == 0);
    CHECK(memcmp(capture.bytes + idle_len, READY_ACTIVE_LINE, active_len) == 0);

    size_t newlines = 0;
    for (size_t i = 0; i < capture.len; ++i) {
        if (capture.bytes[i] == '\n') {
            newlines++;
        }
    }
    CHECK(newlines == 2);
}

static void test_oversized_record_fails_without_output(void)
{
    capture_sink_t capture = {0};
    char oversized[WQ_JSONL_MAX_RECORD_BYTES + 1];
    memset(oversized, 'x', sizeof(oversized) - 1U);
    oversized[sizeof(oversized) - 1U] = '\0';
    CHECK(!wq_jsonl_emit(capture_sink, &capture, "%s", oversized));
    CHECK(capture.len == 0);
    CHECK(capture.calls == 0);
}

int main(void)
{
    test_one_ready_is_one_complete_jsonl_record();
    test_active_ready_has_bounded_quest_state();
    test_two_ready_responses_are_two_records();
    test_oversized_record_fails_without_output();

    if (s_failures != 0) {
        fprintf(stderr, "%d JSONL writer test(s) failed\n", s_failures);
        return 1;
    }
    puts("jsonl_writer_test: PASS");
    return 0;
}
