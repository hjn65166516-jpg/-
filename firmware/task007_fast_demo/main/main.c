/*
 * TASK-007 Phase 2A — PC Bridge <-> ESP32 USB Serial / JSONL demo loop.
 *
 * Deterministic command/event contract (wq-demo-jsonl/1), DEV/DEMO only
 * under DEC-015. Not a production DeviceTransport.
 *
 * Accepted PC -> ESP32 command (closed allowlist, exactly these members):
 *   {"type":"START_FIND_GREEN","request_id":"<bounded string>"}
 *
 * ESP32 -> PC responses (one JSON object per line):
 *   {"type":"READY","fw":"task007-p2a","schema":"wq-demo-jsonl/1",
 *    "lcd":"ok","button":"ok","camera":"ok"}
 *   {"type":"ACK","request_id":"<same>","status":"accepted"}
 *   {"type":"QUEST_STARTED","request_id":"<same>","quest":"FIND_GREEN",
 *    "start_count":1}
 *   {"type":"ERROR","request_id":<string|null>,"code":"<closed code>"}
 *   {"type":"BUTTON_PRESSED","button":"GPIO1","count":<n>}
 *   {"type":"CAPTURE_START","count":<n>}
 *   {"type":"CAPTURE_OK","count":<n>,"width":240,"height":240,
 *    "format":"RGB565","len":115200}
 *   {"type":"CAPTURE_ERROR","count":<n>,"code":"<closed code>"}
 *
 * BUTTON_PRESSED never accepts input and never changes the quest FSM. While
 * FIND_GREEN is inactive it is a device -> PC event only. While FIND_GREEN
 * is active, one accepted press additionally triggers exactly one camera
 * capture (CAPTURE_START then CAPTURE_OK or CAPTURE_ERROR). Held presses do
 * not repeat captures: the button re-arms only after a stable release. No
 * pixel data is transmitted, persisted, or uploaded in Phase 2A.
 *
 * start_count is the deterministic number of quests actually started since
 * boot. A duplicate request_id replays the identical response pair without
 * incrementing start_count (idempotency evidence for AC-P1-07).
 *
 * Failure is always closed: malformed, unknown, oversized, or out-of-state
 * input is rejected with an ERROR and never reaches hardware. The LCD only
 * ever renders fixed internal strings, never received text.
 */

#include <stdio.h>
#include <string.h>
#include <unistd.h>

#include "freertos/FreeRTOS.h"
#include "freertos/task.h"

#include "button.h"
#include "camera_demo.h"
#include "lcd_demo.h"
#include "protocol.h"

#define FW_NAME     "task007-p2a"
#define SCHEMA_NAME "wq-demo-jsonl/1"

static wq_fsm_state_t s_state = WQ_FSM_IDLE;
static char s_active_request_id[WQ_REQUEST_ID_MAX_LEN + 1] = {0};
static uint32_t s_start_count = 0;
static uint32_t s_capture_count = 0;

static void emit_ready(bool lcd_ok, bool button_ok, bool camera_ok)
{
    printf("{\"type\":\"READY\",\"fw\":\"%s\",\"schema\":\"%s\","
           "\"lcd\":\"%s\",\"button\":\"%s\",\"camera\":\"%s\"}\n",
           FW_NAME, SCHEMA_NAME, lcd_ok ? "ok" : "unavailable",
           button_ok ? "ok" : "unavailable",
           camera_ok ? "ok" : "unavailable");
    fflush(stdout);
}

static void emit_ack(const char *request_id)
{
    printf("{\"type\":\"ACK\",\"request_id\":\"%s\","
           "\"status\":\"accepted\"}\n",
           request_id);
    fflush(stdout);
}

static void emit_quest_started(const char *request_id)
{
    printf("{\"type\":\"QUEST_STARTED\",\"request_id\":\"%s\","
           "\"quest\":\"FIND_GREEN\",\"start_count\":%lu}\n",
           request_id, (unsigned long)s_start_count);
    fflush(stdout);
}

/* Device -> PC event: one validated GPIO1 press. count is monotonic since
 * boot so the bridge can detect any lost or duplicated event. */
static void emit_button_pressed(uint32_t count)
{
    printf("{\"type\":\"BUTTON_PRESSED\",\"button\":\"GPIO1\","
           "\"count\":%lu}\n",
           (unsigned long)count);
    fflush(stdout);
}

/* Phase 2A capture events. count pairs each CAPTURE_START with its terminal
 * CAPTURE_OK / CAPTURE_ERROR so the bridge can detect loss or duplication. */
static void emit_capture_start(uint32_t count)
{
    printf("{\"type\":\"CAPTURE_START\",\"count\":%lu}\n",
           (unsigned long)count);
    fflush(stdout);
}

static void emit_capture_ok(uint32_t count, const wq_frame_meta_t *meta)
{
    printf("{\"type\":\"CAPTURE_OK\",\"count\":%lu,"
           "\"width\":%lu,\"height\":%lu,\"format\":\"RGB565\","
           "\"len\":%u}\n",
           (unsigned long)count, (unsigned long)meta->width,
           (unsigned long)meta->height, (unsigned)meta->len);
    fflush(stdout);
}

static void emit_capture_error(uint32_t count, const char *code)
{
    printf("{\"type\":\"CAPTURE_ERROR\",\"count\":%lu,"
           "\"code\":\"%s\"}\n",
           (unsigned long)count, code);
    fflush(stdout);
}

/* request_id is NULL for errors where no valid id could be extracted. */
static void emit_error(const char *request_id, const char *code)
{
    if (request_id != NULL) {
        printf("{\"type\":\"ERROR\",\"request_id\":\"%s\","
               "\"code\":\"%s\"}\n",
               request_id, code);
    } else {
        printf("{\"type\":\"ERROR\",\"request_id\":null,"
               "\"code\":\"%s\"}\n",
               code);
    }
    fflush(stdout);
}

typedef enum {
    WQ_LINE_OK = 0,
    WQ_LINE_OVERSIZE,
    WQ_LINE_NO_INPUT,
} wq_line_status_t;

/*
 * Read one byte from stdin.
 *
 * Measured on ESP32-S3 (IDF v5.5): the USB Serial/JTAG console read() does
 * NOT block; it returns -1 while the RX FIFO is momentarily empty, e.g. in
 * the gap between two USB packets of one host write. fgets/fgetc treat that
 * as EOF and abort mid-line (false OVERSIZE + drain desync), so this reader
 * retries empty reads with a bounded wait and only fails closed when the
 * console reports no data at all for the whole window.
 *
 * Two further constraints shape this code:
 *  - Bytes are buffered from read() calls of up to WQ_RX_BUF_BYTES so the
 *    VFS lock is taken once per chunk, not once per byte.
 *  - Every wait is a full FreeRTOS tick (vTaskDelay(1)): with
 *    CONFIG_FREERTOS_HZ=100, sub-tick pdMS_TO_TICKS() values round to 0 and
 *    a "delay" becomes a same-priority yield, starving the idle task until
 *    the task watchdog fires.
 */
#define WQ_RX_BUF_BYTES        64
#define WQ_EMPTY_READ_RETRIES  100 /* mid-line: bridge packet gaps */
#define WQ_FIRST_BYTE_RETRIES  2   /* idle: keep the loop responsive */

static unsigned char s_rx_buffer[WQ_RX_BUF_BYTES];
static size_t s_rx_have = 0;
static size_t s_rx_used = 0;

/* Returns a byte >= 0, -1 when the RX FIFO is momentarily empty, or -2 on
 * true EOF. One read() (one VFS lock) per chunk of up to 64 bytes. */
static int read_byte_buffered(void)
{
    if (s_rx_used < s_rx_have) {
        return (int)s_rx_buffer[s_rx_used++];
    }
    const ssize_t n = read(STDIN_FILENO, s_rx_buffer, sizeof(s_rx_buffer));
    if (n == 0) {
        return -2; /* true EOF */
    }
    if (n < 0) {
        return -1; /* empty right now */
    }
    s_rx_have = (size_t)n;
    s_rx_used = 1;
    return (int)s_rx_buffer[0];
}

static int read_byte_bounded(int max_retries)
{
    for (int attempt = 0; attempt < max_retries; ++attempt) {
        const int byte = read_byte_buffered();
        if (byte >= 0) {
            return byte;
        }
        if (byte == -2) {
            break; /* true EOF: fail closed */
        }
        vTaskDelay(1); /* one full tick: idle task must run */
    }
    return -1;
}

/* Discard bytes until the end of the current (oversized) line. Stops at
 * '\n' so the NEXT line is never consumed. */
static void discard_line_remainder(void)
{
    for (;;) {
        const int ch = read_byte_bounded(WQ_EMPTY_READ_RETRIES);
        if (ch < 0 || ch == '\n') {
            return;
        }
    }
}

static wq_line_status_t wq_read_line(char *line, size_t *out_len)
{
    size_t len = 0;

    for (;;) {
        /* First byte: short wait so the main loop stays responsive for
         * button polling. Mid-line: full budget so a line split across
         * USB packets is still assembled correctly. */
        const int ch = read_byte_bounded(len == 0 ? WQ_FIRST_BYTE_RETRIES
                                                  : WQ_EMPTY_READ_RETRIES);
        if (ch < 0) {
            if (len == 0) {
                return WQ_LINE_NO_INPUT;
            }
            /* Partial line, then the input went silent: fail closed. */
            return WQ_LINE_OVERSIZE;
        }
        if (ch == '\n') {
            while (len > 0 && line[len - 1] == '\r') {
                --len;
            }
            line[len] = '\0';
            *out_len = len;
            return WQ_LINE_OK;
        }
        if (len >= WQ_MAX_LINE_BYTES) {
            discard_line_remainder();
            return WQ_LINE_OVERSIZE;
        }
        line[len++] = (char)ch;
    }
}

static void handle_line(const char *line, size_t len, bool lcd_ok)
{
    if (len == 0) {
        return; /* blank line: no command, no response, no execution */
    }
    if (len > WQ_MAX_LINE_BYTES) {
        emit_error(NULL, "OVERSIZE");
        return;
    }

    wq_command_t command;
    const wq_parse_status_t parse_status =
        wq_parse_command(line, len, &command);
    switch (parse_status) {
        case WQ_PARSE_OK:
            break;
        case WQ_PARSE_MALFORMED_JSON:
            emit_error(NULL, "MALFORMED_JSON");
            return;
        case WQ_PARSE_UNKNOWN_TYPE:
            emit_error(NULL, "UNKNOWN_TYPE");
            return;
        case WQ_PARSE_BAD_REQUEST_ID:
            emit_error(NULL, "BAD_REQUEST_ID");
            return;
        default:
            emit_error(NULL, "MALFORMED_JSON");
            return;
    }

    /* The closed allowlist contains exactly START_FIND_GREEN. */
    const wq_start_decision_t decision = wq_fsm_begin_quest(
        &s_state, s_active_request_id, command.request_id);

    switch (decision) {
        case WQ_START_ACCEPTED:
            s_start_count++;
            emit_ack(command.request_id);
            emit_quest_started(command.request_id);
            if (lcd_ok) {
                /* Fixed canonical label; received text is never rendered. */
                lcd_demo_render("FIND GREEN");
            }
            return;
        case WQ_START_REPLAY:
            /* Idempotent: identical response pair, no state change, no
             * second quest execution, no LCD redraw. */
            emit_ack(command.request_id);
            emit_quest_started(command.request_id);
            return;
        case WQ_START_BUSY:
            emit_error(command.request_id, "STATE_BUSY");
            return;
    }
}

void app_main(void)
{
    setvbuf(stdout, NULL, _IONBF, 0);

    const bool lcd_ok = lcd_demo_init();

    static wq_button_t button;
    const bool button_ok = wq_button_init(&button) == ESP_OK;

    const bool camera_ok = wq_camera_init() == ESP_OK;

    emit_ready(lcd_ok, button_ok, camera_ok);

    static char line[WQ_MAX_LINE_BYTES + 1];

    for (;;) {
        if (wq_button_poll(&button)) {
            emit_button_pressed(button.press_count);

            /* Capture is gated: only an accepted press while FIND_GREEN is
             * active reaches the camera, and exactly once per press/release
             * cycle (the button re-arms only after a stable release). */
            if (s_state == WQ_FSM_QUEST_ACTIVE) {
                if (!camera_ok) {
                    emit_capture_error(0, "CAMERA_UNAVAILABLE");
                } else {
                    s_capture_count++;
                    emit_capture_start(s_capture_count);
                    wq_frame_meta_t meta;
                    switch (wq_camera_capture_one(&meta)) {
                        case WQ_CAPTURE_OK:
                            emit_capture_ok(s_capture_count, &meta);
                            break;
                        case WQ_CAPTURE_TIMEOUT:
                            emit_capture_error(s_capture_count,
                                               "FRAME_TIMEOUT");
                            break;
                        case WQ_CAPTURE_EMPTY:
                            emit_capture_error(s_capture_count,
                                               "FRAME_EMPTY");
                            break;
                    }
                }
            }
        }

        size_t len = 0;
        const wq_line_status_t status = wq_read_line(line, &len);
        if (status == WQ_LINE_NO_INPUT) {
            /* >= 1 full tick: the idle task must run (task watchdog). The
             * resulting ~10 ms cadence also paces the button debounce. */
            vTaskDelay(pdMS_TO_TICKS(10));
            continue;
        }
        if (status == WQ_LINE_OVERSIZE) {
            emit_error(NULL, "OVERSIZE");
            continue;
        }
        handle_line(line, len, lcd_ok);
    }
}
