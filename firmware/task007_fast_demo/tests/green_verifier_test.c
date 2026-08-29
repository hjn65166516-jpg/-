#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>

#include "green_verifier.h"

static uint8_t s_frame[WQ_GREEN_FRAME_LEN];

static uint16_t rgb565(uint8_t r, uint8_t g, uint8_t b)
{
    return (uint16_t)(((uint16_t)(r >> 3) << 11) |
                      ((uint16_t)(g >> 2) << 5) |
                      (uint16_t)(b >> 3));
}

static void set_pixel(uint32_t x, uint32_t y, uint16_t pixel)
{
    const size_t offset = ((size_t)y * WQ_GREEN_FRAME_WIDTH + x) * 2U;
    s_frame[offset] = (uint8_t)(pixel >> 8);
    s_frame[offset + 1] = (uint8_t)pixel;
}

static void fill(uint8_t r, uint8_t g, uint8_t b)
{
    const uint16_t pixel = rgb565(r, g, b);
    for (uint32_t y = 0; y < WQ_GREEN_FRAME_HEIGHT; ++y) {
        for (uint32_t x = 0; x < WQ_GREEN_FRAME_WIDTH; ++x) {
            set_pixel(x, y, pixel);
        }
    }
}

static wq_verify_output_t verify(void)
{
    wq_verify_output_t output;
    assert(wq_green_verify_rgb565(
               s_frame, sizeof(s_frame), WQ_GREEN_FRAME_WIDTH,
               WQ_GREEN_FRAME_HEIGHT, &output) == WQ_VERIFIER_OK);
    return output;
}

static void expect_solid(uint8_t r, uint8_t g, uint8_t b,
                         wq_verify_result_t expected)
{
    fill(r, g, b);
    assert(verify().result == expected);
}

static void test_threshold_boundaries(void)
{
    wq_verify_result_t result;
    assert(wq_green_classify_ratio_bp(800, &result) == WQ_VERIFIER_OK);
    assert(result == WQ_VERIFY_FAIL);
    assert(wq_green_classify_ratio_bp(801, &result) == WQ_VERIFIER_OK);
    assert(result == WQ_VERIFY_UNCERTAIN);
    assert(wq_green_classify_ratio_bp(2499, &result) == WQ_VERIFIER_OK);
    assert(result == WQ_VERIFY_UNCERTAIN);
    assert(wq_green_classify_ratio_bp(2500, &result) == WQ_VERIFIER_OK);
    assert(result == WQ_VERIFY_SUCCESS);
    assert(wq_green_classify_ratio_bp(10001, &result) ==
           WQ_VERIFIER_INVALID_INPUT);
    assert(wq_green_classify_ratio_bp(0, NULL) == WQ_VERIFIER_INVALID_INPUT);
}

static void test_solid_colors(void)
{
    expect_solid(0, 255, 0, WQ_VERIFY_SUCCESS);   /* strong green */
    expect_solid(0, 80, 0, WQ_VERIFY_SUCCESS);    /* accepted dark green */
    expect_solid(255, 0, 0, WQ_VERIFY_FAIL);      /* red */
    expect_solid(0, 0, 255, WQ_VERIFY_FAIL);      /* blue */
    expect_solid(255, 255, 255, WQ_VERIFY_FAIL);  /* white */
    expect_solid(0, 0, 0, WQ_VERIFY_FAIL);        /* black */
    expect_solid(128, 128, 128, WQ_VERIFY_FAIL);  /* gray */
    expect_solid(255, 255, 0, WQ_VERIFY_FAIL);    /* yellow */
    expect_solid(80, 100, 80, WQ_VERIFY_FAIL);    /* low saturation */
    expect_solid(160, 200, 0, WQ_VERIFY_FAIL);    /* yellow-green */
    expect_solid(0, 255, 240, WQ_VERIFY_FAIL);    /* cyan-green */
}

static void test_spatial_strategy_and_byte_order(void)
{
    fill(255, 0, 0);
    for (uint32_t y = WQ_GREEN_ROI_MIN; y < WQ_GREEN_ROI_MAX; ++y) {
        for (uint32_t x = WQ_GREEN_ROI_MIN; x < WQ_GREEN_ROI_MAX; ++x) {
            set_pixel(x, y, rgb565(0, 255, 0));
        }
    }
    const wq_verify_output_t central = verify();
    assert(central.result == WQ_VERIFY_SUCCESS);
    assert(central.green_ratio_bp == 8400);

    /* Big-endian 0x07e0 is green. Reversing every pair yields 0xe007,
     * which must not be interpreted as green. */
    fill(0, 255, 0);
    for (size_t i = 0; i < sizeof(s_frame); i += 2U) {
        const uint8_t tmp = s_frame[i];
        s_frame[i] = s_frame[i + 1U];
        s_frame[i + 1U] = tmp;
    }
    assert(verify().result == WQ_VERIFY_FAIL);
}

static void test_explicit_mapping_uses_shared_decoder(void)
{
    fill(0, 255, 0);
    for (size_t i = 0; i < sizeof(s_frame); i += 2U) {
        const uint8_t tmp = s_frame[i];
        s_frame[i] = s_frame[i + 1U];
        s_frame[i + 1U] = tmp;
    }
    wq_verify_output_t output = {0};
    assert(wq_green_verify_rgb565_mapped(
               s_frame, sizeof(s_frame), WQ_GREEN_FRAME_WIDTH,
               WQ_GREEN_FRAME_HEIGHT, WQ_RGB565_RGB_LE,
               &output) == WQ_VERIFIER_OK);
    assert(output.result == WQ_VERIFY_SUCCESS);
}

static void test_fail_uncertain_success_frames(void)
{
    /* Modify sampled pixels only. Ten percent of central samples produces
     * 8.4% combined evidence: UNCERTAIN under the frozen score. */
    fill(255, 0, 0);
    uint32_t changed = 0;
    for (uint32_t y = 50; y < WQ_GREEN_ROI_MAX && changed < 130;
         y += WQ_GREEN_SAMPLE_STEP) {
        for (uint32_t x = 50; x < WQ_GREEN_ROI_MAX && changed < 130;
             x += WQ_GREEN_SAMPLE_STEP) {
            set_pixel(x, y, rgb565(0, 255, 0));
            changed++;
        }
    }
    const wq_verify_output_t uncertain = verify();
    assert(uncertain.result == WQ_VERIFY_UNCERTAIN);

    fill(255, 0, 0);
    assert(verify().result == WQ_VERIFY_FAIL);

    fill(0, 255, 0);
    assert(verify().result == WQ_VERIFY_SUCCESS);
}

static void test_invalid_input_and_determinism(void)
{
    wq_verify_output_t output;
    assert(wq_green_verify_rgb565(NULL, sizeof(s_frame), 240, 240, &output) ==
           WQ_VERIFIER_INVALID_INPUT);
    assert(wq_green_verify_rgb565(s_frame, sizeof(s_frame) - 1U, 240, 240,
                                  &output) == WQ_VERIFIER_INVALID_INPUT);
    assert(wq_green_verify_rgb565(s_frame, sizeof(s_frame), 239, 240,
                                  &output) == WQ_VERIFIER_INVALID_INPUT);
    assert(wq_green_verify_rgb565(s_frame, sizeof(s_frame), 240, 239,
                                  &output) == WQ_VERIFIER_INVALID_INPUT);
    assert(wq_green_verify_rgb565(s_frame, sizeof(s_frame), 240, 240, NULL) ==
           WQ_VERIFIER_INVALID_INPUT);

    fill(0, 255, 0);
    const wq_verify_output_t expected = verify();
    for (uint32_t i = 0; i < 10000; ++i) {
        const wq_verify_output_t actual = verify();
        assert(actual.result == expected.result);
        assert(actual.green_ratio_bp == expected.green_ratio_bp);
    }
}

int main(void)
{
    test_threshold_boundaries();
    test_solid_colors();
    test_spatial_strategy_and_byte_order();
    test_explicit_mapping_uses_shared_decoder();
    test_fail_uncertain_success_frames();
    test_invalid_input_and_determinism();
    puts("green_verifier_test: PASS");
    return 0;
}
