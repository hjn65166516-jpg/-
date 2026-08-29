/* Bounded aggregate RGB565 diagnostics; no raw pixel output or ownership. */
#pragma once

#include <stddef.h>
#include <stdint.h>

typedef enum {
    WQ_COLOR_DIAG_OK = 0,
    WQ_COLOR_DIAG_INVALID_INPUT,
} wq_color_diag_status_t;

typedef struct {
    uint16_t sample_count;
    uint8_t avg_r;
    uint8_t avg_g;
    uint8_t avg_b;
    uint8_t max_r;
    uint8_t max_g;
    uint8_t max_b;
    uint8_t min_r;
    uint8_t min_g;
    uint8_t min_b;
    uint16_t pass_count;
    uint16_t reject_g_low;
    uint16_t reject_gr_delta;
    uint16_t reject_gb_delta;
    uint16_t reject_spread;
    uint16_t reject_gr_ratio;
    uint16_t reject_gb_ratio;
} wq_color_order_diag_t;

typedef struct {
    /* A: packed = (buf[0] << 8) | buf[1] */
    wq_color_order_diag_t order_a_be;
    /* B: packed = (buf[1] << 8) | buf[0] */
    wq_color_order_diag_t order_b_le;
} wq_camera_color_diag_t;

/*
 * Evaluate both byte interpretations over the same 3600 whole-frame sample
 * coordinates as the authoritative verifier. Reject counters are
 * independent condition-failure counts and may overlap. No frame bytes are
 * retained, serialized, persisted, or uploaded.
 */
wq_color_diag_status_t wq_camera_color_diag_compute(
    const uint8_t *frame, size_t len, uint32_t width, uint32_t height,
    wq_camera_color_diag_t *out);
