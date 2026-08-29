#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>

#include "rgb565_pipeline.h"

static void expect_decode(const uint8_t pixel[2], wq_rgb565_mapping_t mapping,
                          uint8_t r, uint8_t g, uint8_t b)
{
    wq_rgb888_pixel_t out = {0};
    assert(wq_rgb565_decode(pixel, mapping, &out));
    assert(out.r == r && out.g == g && out.b == b);
}

static void test_four_mappings(void)
{
    const uint8_t red_be[] = {0xf8, 0x00};
    const uint8_t red_le[] = {0x00, 0xf8};
    expect_decode(red_be, WQ_RGB565_RGB_BE, 255, 0, 0);
    expect_decode(red_le, WQ_RGB565_RGB_LE, 255, 0, 0);
    expect_decode(red_be, WQ_RGB565_BGR_BE, 0, 0, 255);
    expect_decode(red_le, WQ_RGB565_BGR_LE, 0, 0, 255);

    const uint8_t green_be[] = {0x07, 0xe0};
    const uint8_t green_le[] = {0xe0, 0x07};
    expect_decode(green_be, WQ_RGB565_RGB_BE, 0, 255, 0);
    expect_decode(green_le, WQ_RGB565_RGB_LE, 0, 255, 0);
    expect_decode(green_be, WQ_RGB565_BGR_BE, 0, 255, 0);
    expect_decode(green_le, WQ_RGB565_BGR_LE, 0, 255, 0);
}

static void test_lcd_conversion_and_raw_copy(void)
{
    const uint8_t raw[] = {0xf8, 0x00, 0x07, 0xe0, 0x00, 0x1f};
    uint8_t out[sizeof(raw)] = {0};
    assert(wq_rgb565_to_lcd_be(raw, sizeof(raw), WQ_RGB565_RGB_BE,
                               out, sizeof(out)));
    assert(memcmp(raw, out, sizeof(raw)) == 0);

    const uint8_t le[] = {0x00, 0xf8, 0xe0, 0x07, 0x1f, 0x00};
    memset(out, 0, sizeof(out));
    assert(wq_rgb565_to_lcd_be(le, sizeof(le), WQ_RGB565_RGB_LE,
                               out, sizeof(out)));
    assert(memcmp(raw, out, sizeof(raw)) == 0);

    const uint8_t bgr_be[] = {0x00, 0x1f, 0x07, 0xe0, 0xf8, 0x00};
    memset(out, 0, sizeof(out));
    assert(wq_rgb565_to_lcd_be(bgr_be, sizeof(bgr_be), WQ_RGB565_BGR_BE,
                               out, sizeof(out)));
    assert(memcmp(raw, out, sizeof(raw)) == 0);

    const uint8_t bgr_le[] = {0x1f, 0x00, 0xe0, 0x07, 0x00, 0xf8};
    memset(out, 0, sizeof(out));
    assert(wq_rgb565_to_lcd_be(bgr_le, sizeof(bgr_le), WQ_RGB565_BGR_LE,
                               out, sizeof(out)));
    assert(memcmp(raw, out, sizeof(raw)) == 0);
}

static void test_invalid_input(void)
{
    const uint8_t src[] = {0, 0};
    uint8_t out[2];
    wq_rgb888_pixel_t pixel;
    assert(!wq_rgb565_decode(NULL, WQ_RGB565_RGB_BE, &pixel));
    assert(!wq_rgb565_decode(src, (wq_rgb565_mapping_t)99, &pixel));
    assert(!wq_rgb565_to_lcd_be(src, 1, WQ_RGB565_RGB_BE,
                                out, sizeof(out)));
    assert(!wq_rgb565_to_lcd_be(src, sizeof(src), WQ_RGB565_RGB_BE,
                                out, 1));
}

int main(void)
{
    test_four_mappings();
    test_lcd_conversion_and_raw_copy();
    test_invalid_input();
    puts("rgb565_pipeline_test: PASS");
    return 0;
}
