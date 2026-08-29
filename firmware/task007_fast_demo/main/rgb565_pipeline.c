#include "rgb565_pipeline.h"

static bool mapping_is_le(wq_rgb565_mapping_t mapping)
{
    return mapping == WQ_RGB565_RGB_LE || mapping == WQ_RGB565_BGR_LE;
}

static bool mapping_is_bgr(wq_rgb565_mapping_t mapping)
{
    return mapping == WQ_RGB565_BGR_BE || mapping == WQ_RGB565_BGR_LE;
}

bool wq_rgb565_mapping_valid(wq_rgb565_mapping_t mapping)
{
    return mapping == WQ_RGB565_RGB_BE || mapping == WQ_RGB565_RGB_LE ||
           mapping == WQ_RGB565_BGR_BE || mapping == WQ_RGB565_BGR_LE;
}

bool wq_rgb565_decode(const uint8_t pixel[2], wq_rgb565_mapping_t mapping,
                      wq_rgb888_pixel_t *out)
{
    if (pixel == NULL || out == NULL || !wq_rgb565_mapping_valid(mapping)) {
        return false;
    }

    const uint16_t packed = mapping_is_le(mapping)
                                ? ((uint16_t)pixel[1] << 8) | pixel[0]
                                : ((uint16_t)pixel[0] << 8) | pixel[1];
    const uint8_t high5 = (uint8_t)((packed >> 11) & 0x1fU);
    const uint8_t g6 = (uint8_t)((packed >> 5) & 0x3fU);
    const uint8_t low5 = (uint8_t)(packed & 0x1fU);
    const uint8_t r5 = mapping_is_bgr(mapping) ? low5 : high5;
    const uint8_t b5 = mapping_is_bgr(mapping) ? high5 : low5;

    out->r = (uint8_t)((r5 << 3) | (r5 >> 2));
    out->g = (uint8_t)((g6 << 2) | (g6 >> 4));
    out->b = (uint8_t)((b5 << 3) | (b5 >> 2));
    return true;
}

bool wq_rgb565_to_lcd_be(const uint8_t *src, size_t len,
                         wq_rgb565_mapping_t mapping, uint8_t *dst,
                         size_t dst_capacity)
{
    if (src == NULL || dst == NULL || (len & 1U) != 0U ||
        dst_capacity < len || !wq_rgb565_mapping_valid(mapping)) {
        return false;
    }

    /* RGB/BE is the deliberate RAW_COPY default. */
    if (mapping == WQ_RGB565_RGB_BE) {
        for (size_t i = 0; i < len; ++i) {
            dst[i] = src[i];
        }
        return true;
    }

    for (size_t i = 0; i < len; i += 2U) {
        wq_rgb888_pixel_t decoded;
        if (!wq_rgb565_decode(src + i, mapping, &decoded)) {
            return false;
        }
        const uint16_t lcd =
            (uint16_t)(((uint16_t)(decoded.r >> 3) << 11) |
                       ((uint16_t)(decoded.g >> 2) << 5) |
                       (uint16_t)(decoded.b >> 3));
        dst[i] = (uint8_t)(lcd >> 8);
        dst[i + 1U] = (uint8_t)lcd;
    }
    return true;
}

const char *wq_rgb565_mapping_name(wq_rgb565_mapping_t mapping)
{
    switch (mapping) {
        case WQ_RGB565_RGB_BE:
            return "RGB_BE_RAW";
        case WQ_RGB565_RGB_LE:
            return "RGB_LE";
        case WQ_RGB565_BGR_BE:
            return "BGR_BE";
        case WQ_RGB565_BGR_LE:
            return "BGR_LE";
        default:
            return "INVALID";
    }
}
