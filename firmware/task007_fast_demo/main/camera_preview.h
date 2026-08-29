/* Single-frame LCD preview using the caller-owned camera frame. */
#pragma once

#include <stddef.h>
#include <stdint.h>

#include "esp_err.h"
#include "rgb565_pipeline.h"

/* Render exactly the same frame supplied to verifier/diagnostics. This
 * function never captures, retains, or returns a camera framebuffer. */
esp_err_t camera_preview_render_frame(const uint8_t *frame, size_t len,
                                      uint32_t width, uint32_t height,
                                      wq_rgb565_mapping_t mapping);
