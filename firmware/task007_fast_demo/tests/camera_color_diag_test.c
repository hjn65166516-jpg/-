#include <stdio.h>
#include <string.h>

#include "camera_color_diag.h"
#include "green_verifier.h"

static int s_failures = 0;
static uint8_t s_frame[WQ_GREEN_FRAME_LEN];

#define CHECK(condition)                                                     \
    do {                                                                     \
        if (!(condition)) {                                                  \
            fprintf(stderr, "FAIL %s:%d: %s\n", __FILE__, __LINE__,         \
                    #condition);                                             \
            s_failures++;                                                    \
        }                                                                    \
    } while (0)

static void fill_bytes(uint8_t first, uint8_t second)
{
    for (size_t i = 0; i < sizeof(s_frame); i += 2U) {
        s_frame[i] = first;
        s_frame[i + 1U] = second;
    }
}

static wq_camera_color_diag_t compute(void)
{
    wq_camera_color_diag_t output = {0};
    CHECK(wq_camera_color_diag_compute(
              s_frame, sizeof(s_frame), WQ_GREEN_FRAME_WIDTH,
              WQ_GREEN_FRAME_HEIGHT, &output) == WQ_COLOR_DIAG_OK);
    return output;
}

static void test_order_a_big_endian_green(void)
{
    fill_bytes(0x07, 0xe0); /* packed A = pure RGB565 green */
    const wq_camera_color_diag_t output = compute();
    const wq_color_order_diag_t *a = &output.order_a_be;
    const wq_color_order_diag_t *b = &output.order_b_le;

    CHECK(a->sample_count == 3600);
    CHECK(a->avg_r == 0 && a->avg_g == 255 && a->avg_b == 0);
    CHECK(a->min_r == 0 && a->min_g == 255 && a->min_b == 0);
    CHECK(a->max_r == 0 && a->max_g == 255 && a->max_b == 0);
    CHECK(a->pass_count == 3600);
    CHECK(a->reject_g_low == 0);
    CHECK(a->reject_gr_delta == 0);
    CHECK(a->reject_gb_delta == 0);
    CHECK(a->reject_spread == 0);
    CHECK(a->reject_gr_ratio == 0);
    CHECK(a->reject_gb_ratio == 0);

    CHECK(b->sample_count == 3600);
    CHECK(b->pass_count == 0);
    CHECK(b->reject_g_low == 3600);
}

static void test_order_b_little_endian_green(void)
{
    fill_bytes(0xe0, 0x07); /* packed B = pure RGB565 green */
    const wq_camera_color_diag_t output = compute();
    CHECK(output.order_a_be.pass_count == 0);
    CHECK(output.order_b_le.avg_r == 0);
    CHECK(output.order_b_le.avg_g == 255);
    CHECK(output.order_b_le.avg_b == 0);
    CHECK(output.order_b_le.pass_count == 3600);
}

static void test_independent_reject_counters(void)
{
    fill_bytes(0xff, 0xff); /* white in both interpretations */
    const wq_camera_color_diag_t output = compute();
    const wq_color_order_diag_t *a = &output.order_a_be;
    CHECK(a->avg_r == 255 && a->avg_g == 255 && a->avg_b == 255);
    CHECK(a->pass_count == 0);
    CHECK(a->reject_g_low == 0);
    CHECK(a->reject_gr_delta == 3600);
    CHECK(a->reject_gb_delta == 3600);
    CHECK(a->reject_spread == 3600);
    CHECK(a->reject_gr_ratio == 3600);
    CHECK(a->reject_gb_ratio == 3600);
}

static void test_diagnostics_do_not_change_verifier_result(void)
{
    fill_bytes(0x07, 0xe0);
    wq_verify_output_t before = {0};
    wq_verify_output_t after = {0};
    wq_camera_color_diag_t diagnostic = {0};
    CHECK(wq_green_verify_rgb565(
              s_frame, sizeof(s_frame), WQ_GREEN_FRAME_WIDTH,
              WQ_GREEN_FRAME_HEIGHT, &before) == WQ_VERIFIER_OK);
    CHECK(wq_camera_color_diag_compute(
              s_frame, sizeof(s_frame), WQ_GREEN_FRAME_WIDTH,
              WQ_GREEN_FRAME_HEIGHT, &diagnostic) == WQ_COLOR_DIAG_OK);
    CHECK(wq_green_verify_rgb565(
              s_frame, sizeof(s_frame), WQ_GREEN_FRAME_WIDTH,
              WQ_GREEN_FRAME_HEIGHT, &after) == WQ_VERIFIER_OK);
    CHECK(before.result == WQ_VERIFY_SUCCESS);
    CHECK(after.result == before.result);
    CHECK(after.green_ratio_bp == before.green_ratio_bp);
}

static void test_invalid_input_fails_closed(void)
{
    wq_camera_color_diag_t output = {0};
    CHECK(wq_camera_color_diag_compute(
              NULL, sizeof(s_frame), WQ_GREEN_FRAME_WIDTH,
              WQ_GREEN_FRAME_HEIGHT, &output) == WQ_COLOR_DIAG_INVALID_INPUT);
    CHECK(wq_camera_color_diag_compute(
              s_frame, sizeof(s_frame) - 1U, WQ_GREEN_FRAME_WIDTH,
              WQ_GREEN_FRAME_HEIGHT, &output) == WQ_COLOR_DIAG_INVALID_INPUT);
}

int main(void)
{
    test_order_a_big_endian_green();
    test_order_b_little_endian_green();
    test_independent_reject_counters();
    test_diagnostics_do_not_change_verifier_result();
    test_invalid_input_fails_closed();

    if (s_failures != 0) {
        fprintf(stderr, "%d camera diagnostic test(s) failed\n", s_failures);
        return 1;
    }
    puts("camera_color_diag_test: PASS");
    return 0;
}
