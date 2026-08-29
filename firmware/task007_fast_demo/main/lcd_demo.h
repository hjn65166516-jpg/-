/*
 * TASK-007 Phase 1 demo LCD surface.
 *
 * Hardware parameters are copied unchanged from the accepted LCD bring-up
 * (tag wonder-quest-hw-lcd-accepted, firmware/bringup/lcd_test): ST7789
 * 240x240, SPI2_HOST 40 MHz mode 0, SCLK=21 MOSI=47 DC=43 CS=44, RGB565
 * big-endian, color invert on. Only fixed internal strings are ever
 * rendered; received serial text is never drawn.
 */
#pragma once

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#include "esp_err.h"
#include "rgb565_pipeline.h"

/* Initialize SPI bus + ST7789 panel and blank the screen. */
bool lcd_demo_init(void);

/* Render one centered fixed string (green 5x7 glyphs, scale 2, black bg). */
esp_err_t lcd_demo_render(const char *text);

/* Copy one full-screen camera frame into the persistent LCD framebuffer,
 * applying the selected source mapping, then submit that persistent buffer.
 * The caller may release its camera framebuffer as soon as this returns. */
esp_err_t lcd_demo_draw_rgb565_frame(const uint8_t *frame, size_t len,
                                     uint32_t width, uint32_t height,
                                     wq_rgb565_mapping_t mapping);

/* ---- Demo screen renders (clear + draw fixed Chinese text) ---- */

void lcd_demo_show_quest_screen(void);
void lcd_demo_show_recognizing(void);
void lcd_demo_show_success(void);
void lcd_demo_show_retry(void);
