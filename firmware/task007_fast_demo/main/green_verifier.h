/*
 * TASK-007 Phase 2B — deterministic local FIND_GREEN verifier.
 *
 * Pure C: no ESP-IDF dependency, heap allocation, floating point, media
 * persistence, or serialization. The caller retains ownership of the
 * read-only RGB565 frame for the entire call.
 */
#pragma once

#include <stddef.h>
#include <stdint.h>

#include "rgb565_pipeline.h"

#define WQ_GREEN_FRAME_WIDTH       240U
#define WQ_GREEN_FRAME_HEIGHT      240U
#define WQ_GREEN_FRAME_LEN         115200U
#define WQ_GREEN_SAMPLE_STEP       4U
#define WQ_GREEN_ROI_MIN           48U
#define WQ_GREEN_ROI_MAX           192U

#define WQ_GREEN_MIN_LEVEL         72U
#define WQ_GREEN_MIN_DOMINANCE     24U
#define WQ_GREEN_MIN_SPREAD        32U

#define WQ_GREEN_FAIL_THRESHOLD_BP     800U
#define WQ_GREEN_SUCCESS_THRESHOLD_BP 2500U

typedef enum {
    WQ_VERIFY_SUCCESS = 0,
    WQ_VERIFY_FAIL,
    WQ_VERIFY_UNCERTAIN,
} wq_verify_result_t;

typedef enum {
    WQ_VERIFIER_OK = 0,
    WQ_VERIFIER_INVALID_INPUT,
} wq_verifier_status_t;

typedef struct {
    wq_verify_result_t result;
    uint16_t green_ratio_bp; /* 0..10000 basis points */
} wq_verify_output_t;

/* Classify an already-computed bounded score. Exposed so exact threshold
 * boundaries are tested without constructing approximate image ratios. */
wq_verifier_status_t wq_green_classify_ratio_bp(
    uint16_t green_ratio_bp, wq_verify_result_t *out_result);

/* Verify one exact 240x240 RGB565 frame. Each pixel is two bytes in
 * high-byte/low-byte order, matching the resolved esp32-camera component.
 * Invalid input fails closed and does not produce a diagnostic result. */
wq_verifier_status_t wq_green_verify_rgb565(
    const uint8_t *frame, size_t len, uint32_t width, uint32_t height,
    wq_verify_output_t *out);

/* Same frozen verifier with an explicit, field-calibrated source mapping. */
wq_verifier_status_t wq_green_verify_rgb565_mapped(
    const uint8_t *frame, size_t len, uint32_t width, uint32_t height,
    wq_rgb565_mapping_t mapping, wq_verify_output_t *out);
