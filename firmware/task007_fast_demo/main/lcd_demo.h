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

#include "esp_err.h"

/* Initialize SPI bus + ST7789 panel and blank the screen. */
bool lcd_demo_init(void);

/* Render one centered fixed string (green 5x7 glyphs, scale 2, black bg). */
esp_err_t lcd_demo_render(const char *text);
