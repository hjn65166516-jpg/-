/* Shared, deterministic RGB565 byte/channel interpretation. */
#pragma once

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

typedef enum {
    WQ_RGB565_RGB_BE = 0, /* source bytes: RGB565 high byte, low byte */
    WQ_RGB565_RGB_LE,     /* source bytes: RGB565 low byte, high byte */
    WQ_RGB565_BGR_BE,     /* source bits: BGR565, high byte, low byte */
    WQ_RGB565_BGR_LE,     /* source bits: BGR565, low byte, high byte */
} wq_rgb565_mapping_t;

#define WQ_RGB565_DEFAULT_MAPPING WQ_RGB565_RGB_BE

typedef struct {
    uint8_t r;
    uint8_t g;
    uint8_t b;
} wq_rgb888_pixel_t;

bool wq_rgb565_mapping_valid(wq_rgb565_mapping_t mapping);

/* Decode one source pixel according to the selected source mapping. */
bool wq_rgb565_decode(const uint8_t pixel[2], wq_rgb565_mapping_t mapping,
                      wq_rgb888_pixel_t *out);

/* Convert a complete source buffer to the LCD's RGB565 big-endian order. */
bool wq_rgb565_to_lcd_be(const uint8_t *src, size_t len,
                         wq_rgb565_mapping_t mapping, uint8_t *dst,
                         size_t dst_capacity);

const char *wq_rgb565_mapping_name(wq_rgb565_mapping_t mapping);
