/*
 * TASK-007 Phase 2A — GC2145 single-frame capture surface.
 *
 * Hardware mapping and capture configuration are copied unchanged from the
 * accepted camera bring-up (tag wonder-quest-hw-camera-accepted,
 * firmware/bringup/camera_test): GC2145 over DVP 8-bit + SCCB, XCLK 20 MHz,
 * RGB565 240x240, 2 framebuffers in PSRAM, grab-latest.
 *
 * Fail-closed: any init error, a missing sensor, or a PID other than 0x2145
 * leaves the camera unavailable. No capture is ever attempted then.
 */
#pragma once

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#include "esp_err.h"

#define WQ_CAMERA_EXPECTED_PID 0x2145

/*
 * Initialize the camera exactly per the accepted bring-up, including the
 * GC2145 capture-engine restart sequence. Returns ESP_OK only when the
 * sensor was detected as GC2145 and streaming was started.
 */
esp_err_t wq_camera_init(void);

bool wq_camera_is_ready(void);

typedef enum {
    WQ_CAPTURE_OK = 0,     /* one frame with non-zero length captured */
    WQ_CAPTURE_TIMEOUT,    /* no frame arrived within the bounded wait */
    WQ_CAPTURE_EMPTY,      /* a frame arrived but had zero length */
} wq_capture_status_t;

typedef struct {
    uint32_t width;
    uint32_t height;
    size_t len; /* bytes */
} wq_frame_meta_t;

/*
 * Capture exactly one frame (grab-latest) and return its metadata. The
 * frame buffer is returned to the driver before this call exits: no pixel
 * data leaves this function, is persisted, or is transmitted.
 */
wq_capture_status_t wq_camera_capture_one(wq_frame_meta_t *meta);
