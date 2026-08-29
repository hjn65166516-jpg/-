#include "camera_preview.h"

#include "lcd_demo.h"

esp_err_t camera_preview_render_frame(const uint8_t *frame, size_t len,
                                      uint32_t width, uint32_t height,
                                      wq_rgb565_mapping_t mapping)
{
    return lcd_demo_draw_rgb565_frame(frame, len, width, height, mapping);
}
