/*
 * TASK-007 Phase 2B — local deterministic FIND_GREEN verifier.
 *
 * Deterministic command/event contract (wq-demo-jsonl/1), DEV/DEMO only
 * under DEC-015. Not a production DeviceTransport.
 *
 * Accepted PC -> ESP32 commands (closed schemas):
 *   {"type":"GET_READY"}
 *   {"type":"START_FIND_GREEN","request_id":"<bounded string>"}
 *
 * ESP32 -> PC responses (one JSON object per line):
 *   {"type":"READY","fw":"task007-p2b","schema":"wq-demo-jsonl/1",
 *    "lcd":"ok","button":"ok","camera":"ok",
 *    "fsm_state":"IDLE|QUEST_ACTIVE","quest":null|"FIND_GREEN",
 *    "start_count":<n>}
 *   {"type":"ACK","request_id":"<same>","status":"accepted"}
 *   {"type":"QUEST_STARTED","request_id":"<same>","quest":"FIND_GREEN",
 *    "start_count":1}
 *   {"type":"ERROR","request_id":<string|null>,"code":"<closed code>"}
 *   {"type":"BUTTON_PRESSED","button":"GPIO1","count":<n>}
 *   {"type":"BUTTON_DIAG","button_state":"HELD|ARMED",
 *    "raw_level":0|1,"event_count":<n>}
 *   {"type":"CAPTURE_START","count":<n>}
 *   {"type":"CAPTURE_OK","count":<n>,"width":240,"height":240,
 *    "format":"RGB565","len":115200}
 *   {"type":"CAPTURE_ERROR","count":<n>,"code":"<closed code>"}
 *   {"type":"VERIFY_RESULT","count":<n>,"quest":"FIND_GREEN",
 *    "result":"SUCCESS|FAIL|UNCERTAIN","green_ratio_bp":<0..10000>}
 *   {"type":"VERIFY_ERROR","count":<n>,"quest":"FIND_GREEN",
 *    "code":"INVALID_FRAME"}
 *   {"type":"CAMERA_COLOR_DIAG","count":<n>,"order":"A_BE|B_LE",
 *    <bounded aggregate fields only>}
 *   {"type":"PERF_METRIC","count":<n>,"capture_us":<n>,
 *    "verifier_us":<n>}
 *
 * BUTTON_PRESSED never accepts input and never changes the quest FSM. While
 * FIND_GREEN is inactive it is a device -> PC event only. While FIND_GREEN
 * is active, one accepted press additionally triggers exactly one camera
 * capture (CAPTURE_START then CAPTURE_OK or CAPTURE_ERROR). Held presses do
 * not repeat captures: the button re-arms only after a stable release. No
 * pixel data is transmitted, persisted, or uploaded. Phase 2B visits the
 * driver-owned frame synchronously, emits only bounded derived evidence,
 * and returns the framebuffer before emitting any serial event.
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

#include "esp_timer.h"

#include "button.h"
#include "camera_color_diag.h"
#include "camera_demo.h"
#include "camera_preview.h"
#include "demo_fsm.h"
#include "green_verifier.h"
#include "jsonl_writer.h"
#include "lcd_demo.h"
#include "protocol.h"

static wq_fsm_state_t s_state = WQ_FSM_IDLE;
static char s_active_request_id[WQ_REQUEST_ID_MAX_LEN + 1] = {0};
static uint32_t s_start_count = 0;
static uint32_t s_capture_count = 0;

/* Field-calibration switch. Keep RGB_BE for the first RAW_COPY preview;
 * change only after the physical five-color procedure identifies a mapping. */
#define WQ_CAMERA_RGB565_MAPPING WQ_RGB565_DEFAULT_MAPPING

/* Source inspection confirms that app_main is the sole protocol producer:
 * no other project task writes JSONL, so a mutex would add no protection.
 * The common writer still handles a console short write by completing the
 * same bounded record before any later event can begin. */
static ptrdiff_t console_sink(const uint8_t *data, size_t len, void *context)
{
    (void)context;
    return (ptrdiff_t)write(STDOUT_FILENO, data, len);
}

static void emit_ready(bool lcd_ok, bool button_ok, bool camera_ok)
{
    (void)wq_jsonl_emit_ready(console_sink, NULL, lcd_ok, button_ok,
                              camera_ok,
                              s_state == WQ_FSM_QUEST_ACTIVE,
                              s_start_count);
}

static void emit_ack(const char *request_id)
{
    (void)wq_jsonl_emit(console_sink, NULL,
                        "{\"type\":\"ACK\",\"request_id\":\"%s\","
                        "\"status\":\"accepted\"}",
                        request_id);
}

static void emit_quest_started(const char *request_id)
{
    (void)wq_jsonl_emit(
        console_sink, NULL,
        "{\"type\":\"QUEST_STARTED\",\"request_id\":\"%s\","
        "\"quest\":\"FIND_GREEN\",\"start_count\":%lu}",
        request_id, (unsigned long)s_start_count);
}

/* Device -> PC event: one validated GPIO1 press. count is monotonic since
 * boot so the bridge can detect any lost or duplicated event. */
static void emit_button_pressed(uint32_t count)
{
    (void)wq_jsonl_emit(
        console_sink, NULL,
        "{\"type\":\"BUTTON_PRESSED\",\"button\":\"GPIO1\","
        "\"count\":%lu}",
        (unsigned long)count);
}

/* Bounded transition evidence only. WAIT_IDLE -> ARMED is intentionally not
 * emitted during boot, so the first host-visible record remains solicited by
 * GET_READY. No raw-level streaming is performed. */
static void emit_button_diag(wq_button_state_t state, int raw_level,
                             uint32_t event_count)
{
    const char *state_name = state == WQ_BUTTON_HELD ? "HELD" : "ARMED";
    (void)wq_jsonl_emit(
        console_sink, NULL,
        "{\"type\":\"BUTTON_DIAG\",\"button_state\":\"%s\","
        "\"raw_level\":%d,\"event_count\":%lu}",
        state_name, raw_level, (unsigned long)event_count);
}

/* Phase 2A capture events. count pairs each CAPTURE_START with its terminal
 * CAPTURE_OK / CAPTURE_ERROR so the bridge can detect loss or duplication. */
static void emit_capture_start(uint32_t count)
{
    (void)wq_jsonl_emit(console_sink, NULL,
                        "{\"type\":\"CAPTURE_START\",\"count\":%lu}",
                        (unsigned long)count);
}

static void emit_capture_ok(uint32_t count, const wq_frame_meta_t *meta)
{
    (void)wq_jsonl_emit(
        console_sink, NULL,
        "{\"type\":\"CAPTURE_OK\",\"count\":%lu,"
        "\"width\":%lu,\"height\":%lu,\"format\":\"RGB565\","
        "\"len\":%u}",
        (unsigned long)count, (unsigned long)meta->width,
        (unsigned long)meta->height, (unsigned)meta->len);
}

static void emit_capture_error(uint32_t count, const char *code)
{
    (void)wq_jsonl_emit(
        console_sink, NULL,
        "{\"type\":\"CAPTURE_ERROR\",\"count\":%lu,"
        "\"code\":\"%s\"}",
        (unsigned long)count, code);
}

static const char *verify_result_name(wq_verify_result_t result)
{
    switch (result) {
        case WQ_VERIFY_SUCCESS:
            return "SUCCESS";
        case WQ_VERIFY_FAIL:
            return "FAIL";
        case WQ_VERIFY_UNCERTAIN:
            return "UNCERTAIN";
    }
    return NULL;
}

static void emit_verify_result(uint32_t count,
                               const wq_verify_output_t *output)
{
    const char *result = verify_result_name(output->result);
    if (result == NULL) {
        (void)wq_jsonl_emit(
            console_sink, NULL,
            "{\"type\":\"VERIFY_ERROR\",\"count\":%lu,"
            "\"quest\":\"FIND_GREEN\",\"code\":\"INVALID_FRAME\"}",
            (unsigned long)count);
    } else {
        (void)wq_jsonl_emit(
            console_sink, NULL,
            "{\"type\":\"VERIFY_RESULT\",\"count\":%lu,"
            "\"quest\":\"FIND_GREEN\",\"result\":\"%s\","
            "\"green_ratio_bp\":%u}",
            (unsigned long)count, result,
            (unsigned)output->green_ratio_bp);
    }
}

static void emit_verify_error(uint32_t count)
{
    (void)wq_jsonl_emit(
        console_sink, NULL,
        "{\"type\":\"VERIFY_ERROR\",\"count\":%lu,"
        "\"quest\":\"FIND_GREEN\",\"code\":\"INVALID_FRAME\"}",
        (unsigned long)count);
}

static void emit_camera_color_diag(uint32_t count, const char *order,
                                   const wq_color_order_diag_t *diag)
{
    (void)wq_jsonl_emit(
        console_sink, NULL,
        "{\"type\":\"CAMERA_COLOR_DIAG\",\"count\":%lu,"
        "\"order\":\"%s\",\"sample_count\":%u,"
        "\"avg_r\":%u,\"avg_g\":%u,\"avg_b\":%u,"
        "\"max_r\":%u,\"max_g\":%u,\"max_b\":%u,"
        "\"min_r\":%u,\"min_g\":%u,\"min_b\":%u,"
        "\"pass_count\":%u,\"reject_g_low\":%u,"
        "\"reject_gr_delta\":%u,\"reject_gb_delta\":%u,"
        "\"reject_spread\":%u,\"reject_gr_ratio\":%u,"
        "\"reject_gb_ratio\":%u}",
        (unsigned long)count, order, (unsigned)diag->sample_count,
        (unsigned)diag->avg_r, (unsigned)diag->avg_g,
        (unsigned)diag->avg_b, (unsigned)diag->max_r,
        (unsigned)diag->max_g, (unsigned)diag->max_b,
        (unsigned)diag->min_r, (unsigned)diag->min_g,
        (unsigned)diag->min_b, (unsigned)diag->pass_count,
        (unsigned)diag->reject_g_low, (unsigned)diag->reject_gr_delta,
        (unsigned)diag->reject_gb_delta, (unsigned)diag->reject_spread,
        (unsigned)diag->reject_gr_ratio, (unsigned)diag->reject_gb_ratio);
}

/* Engineering-only timing is intentionally separate from VERIFY_RESULT. */
static void emit_perf_metric(uint32_t count, uint32_t capture_us,
                             uint32_t verifier_us)
{
    (void)wq_jsonl_emit(
        console_sink, NULL,
        "{\"type\":\"PERF_METRIC\",\"count\":%lu,"
        "\"capture_us\":%lu,\"verifier_us\":%lu}",
        (unsigned long)count, (unsigned long)capture_us,
        (unsigned long)verifier_us);
}

typedef struct {
    wq_verifier_status_t status;
    wq_verify_output_t output;
    uint32_t verifier_us;
    wq_color_diag_status_t diag_status;
    wq_camera_color_diag_t diag;
    bool preview_enabled;
    esp_err_t preview_status;
} wq_verify_context_t;

static void verify_frame(const uint8_t *data, size_t len, uint32_t width,
                         uint32_t height, void *context)
{
    wq_verify_context_t *verify = (wq_verify_context_t *)context;
    if (verify->preview_enabled) {
        verify->preview_status = camera_preview_render_frame(
            data, len, width, height, WQ_CAMERA_RGB565_MAPPING);
    }
    const int64_t started_us = esp_timer_get_time();
    verify->status = wq_green_verify_rgb565_mapped(
        data, len, width, height, WQ_CAMERA_RGB565_MAPPING, &verify->output);
    const int64_t elapsed_us = esp_timer_get_time() - started_us;
    verify->verifier_us = elapsed_us > UINT32_MAX
                              ? UINT32_MAX
                              : (uint32_t)elapsed_us;
    verify->diag_status =
        wq_camera_color_diag_compute(data, len, width, height, &verify->diag);
}

/* request_id is NULL for errors where no valid id could be extracted. */
static void emit_error(const char *request_id, const char *code)
{
    if (request_id != NULL) {
        (void)wq_jsonl_emit(
            console_sink, NULL,
            "{\"type\":\"ERROR\",\"request_id\":\"%s\","
            "\"code\":\"%s\"}",
            request_id, code);
    } else {
        (void)wq_jsonl_emit(
            console_sink, NULL,
            "{\"type\":\"ERROR\",\"request_id\":null,"
            "\"code\":\"%s\"}",
            code);
    }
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

static void handle_line(const char *line, size_t len, bool lcd_ok,
                        bool button_ok, bool camera_ok)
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

    /* Diagnostic handshake only. This return is deliberately before the
     * quest FSM, LCD, button/camera, and verifier execution paths. */
    if (command.cmd == WQ_CMD_GET_READY) {
        emit_ready(lcd_ok, button_ok, camera_ok);
        return;
    }

    /* The only state-changing command is START_FIND_GREEN. */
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

/* ---- Demo capture+verify helpers ---- */

/* Stores the last verify result so the demo FSM can decide SUCCESS/RETRY. */
static wq_verify_output_t s_last_verify_output;
static bool s_last_verify_valid = false;

static void demo_verify_visitor(const uint8_t *data, size_t len,
                                uint32_t width, uint32_t height, void *ctx)
{
    wq_verify_context_t *verify = (wq_verify_context_t *)ctx;
    const int64_t started_us = esp_timer_get_time();
    verify->status = wq_green_verify_rgb565_mapped(
        data, len, width, height, WQ_CAMERA_RGB565_MAPPING, &verify->output);
    const int64_t elapsed_us = esp_timer_get_time() - started_us;
    verify->verifier_us = elapsed_us > UINT32_MAX
                              ? UINT32_MAX
                              : (uint32_t)elapsed_us;
}

static void demo_preview_visitor(const uint8_t *data, size_t len,
                                 uint32_t width, uint32_t height,
                                 void *ctx)
{
    (void)width;
    (void)height;
    (void)ctx;
    camera_preview_render_frame(data, len, 240, 240,
                                WQ_CAMERA_RGB565_MAPPING);
}

static void run_capture_and_verify(bool lcd_ok, bool camera_ok)
{
    (void)lcd_ok;
    if (!camera_ok) {
        emit_capture_error(0, "CAMERA_UNAVAILABLE");
        s_last_verify_valid = false;
        return;
    }
    s_capture_count++;
    emit_capture_start(s_capture_count);
    wq_frame_meta_t meta;
    wq_verify_context_t verify;
    memset(&verify, 0, sizeof(verify));
    verify.status = WQ_VERIFIER_INVALID_INPUT;
    verify.diag_status = WQ_COLOR_DIAG_INVALID_INPUT;
    verify.preview_enabled = false;
    verify.preview_status = ESP_ERR_INVALID_STATE;
    switch (wq_camera_capture_one(&meta, demo_verify_visitor, &verify)) {
        case WQ_CAPTURE_OK:
            emit_capture_ok(s_capture_count, &meta);
            if (verify.status == WQ_VERIFIER_OK) {
                emit_verify_result(s_capture_count, &verify.output);
                s_last_verify_output = verify.output;
                s_last_verify_valid = true;
            } else {
                emit_verify_error(s_capture_count);
                s_last_verify_valid = false;
            }
            emit_perf_metric(s_capture_count, meta.capture_us,
                             verify.verifier_us);
            break;
        case WQ_CAPTURE_TIMEOUT:
            emit_capture_error(s_capture_count, "FRAME_TIMEOUT");
            s_last_verify_valid = false;
            break;
        case WQ_CAPTURE_EMPTY:
            emit_capture_error(s_capture_count, "FRAME_EMPTY");
            s_last_verify_valid = false;
            break;
        case WQ_CAPTURE_FORMAT_MISMATCH:
            emit_capture_error(s_capture_count, "FORMAT_MISMATCH");
            s_last_verify_valid = false;
            break;
    }
}

static bool run_live_preview(bool camera_ok)
{
    if (!camera_ok) {
        return false;
    }
    wq_frame_meta_t meta;
    return wq_camera_capture_one(&meta, demo_preview_visitor, NULL)
           == WQ_CAPTURE_OK;
}

void app_main(void)
{
    setvbuf(stdout, NULL, _IONBF, 0);

    const bool lcd_ok = lcd_demo_init();

    static wq_button_t button;
    const bool button_ok = wq_button_init(&button) == ESP_OK;

    const bool camera_ok = wq_camera_init() == ESP_OK;

    /* ---- Demo FSM ---- */
    static wq_demo_fsm_t demo_fsm;
    wq_demo_fsm_init(&demo_fsm, (uint32_t)(esp_timer_get_time() / 1000));
    bool lcd_dirty = true; /* force initial render */

    /* Quest FSM stays initialized for serial protocol compatibility */
    s_state = WQ_FSM_QUEST_ACTIVE; /* auto-start quest so button captures work */

    static char line[WQ_MAX_LINE_BYTES + 1];

    for (;;) {
        const uint32_t now_ms = (uint32_t)(esp_timer_get_time() / 1000);

        /* Render LCD on state entry or forced dirty */
        if (lcd_dirty) {
            lcd_dirty = false;
            switch (demo_fsm.state) {
                case WQ_DEMO_QUEST_SCREEN:
                    if (lcd_ok) lcd_demo_show_quest_screen();
                    break;
                case WQ_DEMO_FEEDBACK:
                    /* Feedback screen is set by the capture path */
                    break;
                default:
                    break;
            }
        }

        /* Demo FSM tick (handles feedback timeout, single-click expiry) */
        const wq_demo_action_t tick_action = wq_demo_fsm_tick(&demo_fsm,
                                                              now_ms);
        if (tick_action == WQ_DEMO_ACTION_RETURN_QUEST) {
            lcd_dirty = true;
        }

        /* Poll button */
        const wq_button_state_t previous_button_state = button.state;
        const bool button_pressed = wq_button_poll(&button);
        if (button.state != previous_button_state &&
            previous_button_state != WQ_BUTTON_WAIT_IDLE) {
            emit_button_diag(button.state, button.raw_level,
                             button.press_count);
        }

        if (button_pressed) {
            emit_button_pressed(button.press_count);

            /* Feed to demo FSM */
            const wq_demo_action_t action = wq_demo_fsm_click(&demo_fsm,
                                                              now_ms);
            switch (action) {
                case WQ_DEMO_ACTION_ENTER_CAMERA:
                    /* QUEST_SCREEN → CAMERA_MODE: nothing extra needed,
                     * preview runs in the main loop below */
                    break;
                case WQ_DEMO_ACTION_CAPTURE:
                    /* CAMERA_MODE → RECOGNIZING: show message, capture, verify */
                    if (lcd_ok) lcd_demo_show_recognizing();
                    run_capture_and_verify(lcd_ok, camera_ok);
                    {
                        bool is_success = false;
                        if (s_last_verify_valid &&
                            s_last_verify_output.result == WQ_VERIFY_SUCCESS) {
                            is_success = true;
                        }
                        if (is_success) {
                            if (lcd_ok) lcd_demo_show_success();
                        } else {
                            if (lcd_ok) lcd_demo_show_retry();
                        }
                        wq_jsonl_emit(console_sink, NULL,
                            "{\"type\":\"DEMO_RESULT\",\"result\":\"%s\"}",
                            is_success ? "SUCCESS" : "RETRY");
                    }
                    wq_demo_fsm_show_feedback(&demo_fsm, now_ms);
                    break;
                default:
                    break;
            }
        }

        /* Continuous camera preview while in CAMERA_MODE */
        if (demo_fsm.state == WQ_DEMO_CAMERA_MODE && camera_ok && lcd_ok) {
            run_live_preview(camera_ok);
        }

        /* Serial protocol handling (non-blocking) */
        size_t len = 0;
        const wq_line_status_t status = wq_read_line(line, &len);
        if (status == WQ_LINE_NO_INPUT) {
            vTaskDelay(pdMS_TO_TICKS(10));
            continue;
        }
        if (status == WQ_LINE_OVERSIZE) {
            emit_error(NULL, "OVERSIZE");
            continue;
        }
        handle_line(line, len, lcd_ok, button_ok, camera_ok);
    }
}
