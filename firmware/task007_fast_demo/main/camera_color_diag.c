#include "camera_color_diag.h"

#include <string.h>

#include "green_verifier.h"

typedef struct {
    uint32_t sum_r;
    uint32_t sum_g;
    uint32_t sum_b;
    uint8_t max_r;
    uint8_t max_g;
    uint8_t max_b;
    uint8_t min_r;
    uint8_t min_g;
    uint8_t min_b;
    uint16_t sample_count;
    uint16_t pass_count;
    uint16_t reject_g_low;
    uint16_t reject_gr_delta;
    uint16_t reject_gb_delta;
    uint16_t reject_spread;
    uint16_t reject_gr_ratio;
    uint16_t reject_gb_ratio;
} accumulator_t;

static void accumulate(accumulator_t *acc, uint8_t r, uint8_t g, uint8_t b)
{
    const uint8_t max_channel = g > r ? (g > b ? g : b)
                                       : (r > b ? r : b);
    const uint8_t min_channel = g < r ? (g < b ? g : b)
                                       : (r < b ? r : b);
    const bool g_low = g < WQ_GREEN_MIN_LEVEL;
    const bool gr_delta = g < (uint16_t)r + WQ_GREEN_MIN_DOMINANCE;
    const bool gb_delta = g < (uint16_t)b + WQ_GREEN_MIN_DOMINANCE;
    const bool spread =
        (uint16_t)max_channel - min_channel < WQ_GREEN_MIN_SPREAD;
    const bool gr_ratio = 10U * g < 14U * r;
    const bool gb_ratio = 10U * g < 13U * b;

    acc->sample_count++;
    acc->sum_r += r;
    acc->sum_g += g;
    acc->sum_b += b;
    if (r > acc->max_r) acc->max_r = r;
    if (g > acc->max_g) acc->max_g = g;
    if (b > acc->max_b) acc->max_b = b;
    if (r < acc->min_r) acc->min_r = r;
    if (g < acc->min_g) acc->min_g = g;
    if (b < acc->min_b) acc->min_b = b;
    if (g_low) acc->reject_g_low++;
    if (gr_delta) acc->reject_gr_delta++;
    if (gb_delta) acc->reject_gb_delta++;
    if (spread) acc->reject_spread++;
    if (gr_ratio) acc->reject_gr_ratio++;
    if (gb_ratio) acc->reject_gb_ratio++;
    if (!(g_low || gr_delta || gb_delta || spread || gr_ratio || gb_ratio)) {
        acc->pass_count++;
    }
}

static void finish(const accumulator_t *acc, wq_color_order_diag_t *out)
{
    const uint32_t round = acc->sample_count / 2U;
    out->sample_count = acc->sample_count;
    out->avg_r = (uint8_t)((acc->sum_r + round) / acc->sample_count);
    out->avg_g = (uint8_t)((acc->sum_g + round) / acc->sample_count);
    out->avg_b = (uint8_t)((acc->sum_b + round) / acc->sample_count);
    out->max_r = acc->max_r;
    out->max_g = acc->max_g;
    out->max_b = acc->max_b;
    out->min_r = acc->min_r;
    out->min_g = acc->min_g;
    out->min_b = acc->min_b;
    out->pass_count = acc->pass_count;
    out->reject_g_low = acc->reject_g_low;
    out->reject_gr_delta = acc->reject_gr_delta;
    out->reject_gb_delta = acc->reject_gb_delta;
    out->reject_spread = acc->reject_spread;
    out->reject_gr_ratio = acc->reject_gr_ratio;
    out->reject_gb_ratio = acc->reject_gb_ratio;
}

wq_color_diag_status_t wq_camera_color_diag_compute(
    const uint8_t *frame, size_t len, uint32_t width, uint32_t height,
    wq_camera_color_diag_t *out)
{
    if (frame == NULL || out == NULL || width != WQ_GREEN_FRAME_WIDTH ||
        height != WQ_GREEN_FRAME_HEIGHT || len != WQ_GREEN_FRAME_LEN) {
        return WQ_COLOR_DIAG_INVALID_INPUT;
    }

    accumulator_t a = {.min_r = 255, .min_g = 255, .min_b = 255};
    accumulator_t b = {.min_r = 255, .min_g = 255, .min_b = 255};
    for (uint32_t y = WQ_GREEN_SAMPLE_STEP / 2U; y < height;
         y += WQ_GREEN_SAMPLE_STEP) {
        for (uint32_t x = WQ_GREEN_SAMPLE_STEP / 2U; x < width;
             x += WQ_GREEN_SAMPLE_STEP) {
            const uint8_t *pixel = frame + ((size_t)y * width + x) * 2U;
            wq_rgb888_pixel_t decoded;
            (void)wq_rgb565_decode(pixel, WQ_RGB565_RGB_BE, &decoded);
            accumulate(&a, decoded.r, decoded.g, decoded.b);
            (void)wq_rgb565_decode(pixel, WQ_RGB565_RGB_LE, &decoded);
            accumulate(&b, decoded.r, decoded.g, decoded.b);
        }
    }
    if (a.sample_count == 0 || b.sample_count == 0) {
        return WQ_COLOR_DIAG_INVALID_INPUT;
    }

    memset(out, 0, sizeof(*out));
    finish(&a, &out->order_a_be);
    finish(&b, &out->order_b_le);
    return WQ_COLOR_DIAG_OK;
}
