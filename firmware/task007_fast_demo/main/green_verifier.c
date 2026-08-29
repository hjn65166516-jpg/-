#include "green_verifier.h"

#include <stdbool.h>

#define WQ_BASIS_POINTS 10000U

static uint32_t ratio_bp(uint32_t numerator, uint32_t denominator)
{
    return (numerator * WQ_BASIS_POINTS + denominator / 2U) / denominator;
}

static bool pixel_is_green(const uint8_t *pixel, wq_rgb565_mapping_t mapping)
{
    wq_rgb888_pixel_t decoded;
    if (!wq_rgb565_decode(pixel, mapping, &decoded)) {
        return false;
    }
    const uint16_t r = decoded.r;
    const uint16_t g = decoded.g;
    const uint16_t b = decoded.b;
    const uint16_t max_channel = g > r ? (g > b ? g : b)
                                        : (r > b ? r : b);
    const uint16_t min_channel = g < r ? (g < b ? g : b)
                                        : (r < b ? r : b);

    return g >= WQ_GREEN_MIN_LEVEL &&
           g >= r + WQ_GREEN_MIN_DOMINANCE &&
           g >= b + WQ_GREEN_MIN_DOMINANCE &&
           max_channel - min_channel >= WQ_GREEN_MIN_SPREAD &&
           10U * g >= 14U * r &&
           10U * g >= 13U * b;
}

wq_verifier_status_t wq_green_classify_ratio_bp(
    uint16_t green_ratio_bp, wq_verify_result_t *out_result)
{
    if (out_result == NULL || green_ratio_bp > WQ_BASIS_POINTS) {
        return WQ_VERIFIER_INVALID_INPUT;
    }
    if (green_ratio_bp >= WQ_GREEN_SUCCESS_THRESHOLD_BP) {
        *out_result = WQ_VERIFY_SUCCESS;
    } else if (green_ratio_bp <= WQ_GREEN_FAIL_THRESHOLD_BP) {
        *out_result = WQ_VERIFY_FAIL;
    } else {
        *out_result = WQ_VERIFY_UNCERTAIN;
    }
    return WQ_VERIFIER_OK;
}

wq_verifier_status_t wq_green_verify_rgb565(
    const uint8_t *frame, size_t len, uint32_t width, uint32_t height,
    wq_verify_output_t *out)
{
    return wq_green_verify_rgb565_mapped(
        frame, len, width, height, WQ_RGB565_DEFAULT_MAPPING, out);
}

wq_verifier_status_t wq_green_verify_rgb565_mapped(
    const uint8_t *frame, size_t len, uint32_t width, uint32_t height,
    wq_rgb565_mapping_t mapping, wq_verify_output_t *out)
{
    if (frame == NULL || out == NULL || width != WQ_GREEN_FRAME_WIDTH ||
        height != WQ_GREEN_FRAME_HEIGHT || len != WQ_GREEN_FRAME_LEN ||
        !wq_rgb565_mapping_valid(mapping)) {
        return WQ_VERIFIER_INVALID_INPUT;
    }

    uint32_t whole_green = 0;
    uint32_t whole_samples = 0;
    uint32_t central_green = 0;
    uint32_t central_samples = 0;

    for (uint32_t y = WQ_GREEN_SAMPLE_STEP / 2U; y < height;
         y += WQ_GREEN_SAMPLE_STEP) {
        for (uint32_t x = WQ_GREEN_SAMPLE_STEP / 2U; x < width;
             x += WQ_GREEN_SAMPLE_STEP) {
            const size_t offset = ((size_t)y * width + x) * 2U;
            const bool green = pixel_is_green(frame + offset, mapping);
            whole_samples++;
            if (green) {
                whole_green++;
            }
            if (x >= WQ_GREEN_ROI_MIN && x < WQ_GREEN_ROI_MAX &&
                y >= WQ_GREEN_ROI_MIN && y < WQ_GREEN_ROI_MAX) {
                central_samples++;
                if (green) {
                    central_green++;
                }
            }
        }
    }

    /* Fixed geometry guarantees non-zero denominators: 3600 whole samples
     * and 1296 central samples. Keep the guards fail-closed if constants
     * are changed incorrectly in a future reviewed revision. */
    if (whole_samples == 0 || central_samples == 0) {
        return WQ_VERIFIER_INVALID_INPUT;
    }

    const uint32_t whole_ratio = ratio_bp(whole_green, whole_samples);
    const uint32_t central_ratio = ratio_bp(central_green, central_samples);
    const uint32_t central_weighted =
        (3U * central_ratio + whole_ratio + 2U) / 4U;
    const uint32_t score = whole_ratio > central_weighted
                               ? whole_ratio
                               : central_weighted;

    out->green_ratio_bp = (uint16_t)score;
    return wq_green_classify_ratio_bp(out->green_ratio_bp, &out->result);
}
