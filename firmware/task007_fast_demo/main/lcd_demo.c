#include "lcd_demo.h"

#include <stdlib.h>
#include <string.h>

#include "driver/spi_master.h"
#include "esp_heap_caps.h"
#include "esp_lcd_panel_io.h"
#include "esp_lcd_panel_ops.h"
#include "esp_lcd_panel_vendor.h"

/* Accepted LCD bring-up hardware parameters (unchanged). */
#define LCD_SCLK        21
#define LCD_MOSI        47
#define LCD_DC          43
#define LCD_CS          44
#define LCD_RST         -1

#define LCD_H_RES       240
#define LCD_V_RES       240
#define LCD_SPI_FREQ_HZ (40 * 1000 * 1000)
#define LCD_CMD_BITS    8
#define LCD_PARAM_BITS  8

#define COLOR_BLACK 0x0000
#define COLOR_GREEN 0x07E0
#define COLOR_WHITE 0xFFFF

#define GLYPH_WIDTH   5
#define GLYPH_HEIGHT  7
#define GLYPH_ADVANCE 6
#define GLYPH_SCALE   2

static esp_lcd_panel_handle_t s_panel = NULL;
static uint8_t *s_framebuffer = NULL;

/* 5x7 bitmaps, MSB-left. Covers the fixed Phase 1 strings:
 * FIND GREEN, FIND_GREEN, QUEST STARTED, BUSY, READY. */
static uint8_t glyph_row(char c, uint8_t row)
{
    static const uint8_t GLYPH_A[GLYPH_HEIGHT] = {
        0x0E, 0x11, 0x11, 0x1F, 0x11, 0x11, 0x11};
    static const uint8_t GLYPH_B[GLYPH_HEIGHT] = {
        0x1E, 0x11, 0x11, 0x1E, 0x11, 0x11, 0x1E};
    static const uint8_t GLYPH_D[GLYPH_HEIGHT] = {
        0x1E, 0x11, 0x11, 0x11, 0x11, 0x11, 0x1E};
    static const uint8_t GLYPH_E[GLYPH_HEIGHT] = {
        0x1F, 0x10, 0x10, 0x1E, 0x10, 0x10, 0x1F};
    static const uint8_t GLYPH_F[GLYPH_HEIGHT] = {
        0x1F, 0x10, 0x10, 0x1E, 0x10, 0x10, 0x10};
    static const uint8_t GLYPH_G[GLYPH_HEIGHT] = {
        0x0F, 0x10, 0x10, 0x17, 0x11, 0x11, 0x0F};
    static const uint8_t GLYPH_I[GLYPH_HEIGHT] = {
        0x0E, 0x04, 0x04, 0x04, 0x04, 0x04, 0x0E};
    static const uint8_t GLYPH_N[GLYPH_HEIGHT] = {
        0x11, 0x19, 0x15, 0x13, 0x11, 0x11, 0x11};
    static const uint8_t GLYPH_Q[GLYPH_HEIGHT] = {
        0x0E, 0x11, 0x11, 0x11, 0x15, 0x12, 0x0D};
    static const uint8_t GLYPH_R[GLYPH_HEIGHT] = {
        0x1E, 0x11, 0x11, 0x1E, 0x14, 0x12, 0x11};
    static const uint8_t GLYPH_S[GLYPH_HEIGHT] = {
        0x0F, 0x10, 0x10, 0x0E, 0x01, 0x01, 0x1E};
    static const uint8_t GLYPH_T[GLYPH_HEIGHT] = {
        0x1F, 0x04, 0x04, 0x04, 0x04, 0x04, 0x04};
    static const uint8_t GLYPH_U[GLYPH_HEIGHT] = {
        0x11, 0x11, 0x11, 0x11, 0x11, 0x11, 0x0E};
    static const uint8_t GLYPH_Y[GLYPH_HEIGHT] = {
        0x11, 0x11, 0x0A, 0x04, 0x04, 0x04, 0x04};
    static const uint8_t GLYPH_UNDERSCORE[GLYPH_HEIGHT] = {
        0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x1F};

    const uint8_t *glyph = NULL;
    switch (c) {
        case 'A': glyph = GLYPH_A; break;
        case 'B': glyph = GLYPH_B; break;
        case 'D': glyph = GLYPH_D; break;
        case 'E': glyph = GLYPH_E; break;
        case 'F': glyph = GLYPH_F; break;
        case 'G': glyph = GLYPH_G; break;
        case 'I': glyph = GLYPH_I; break;
        case 'N': glyph = GLYPH_N; break;
        case 'Q': glyph = GLYPH_Q; break;
        case 'R': glyph = GLYPH_R; break;
        case 'S': glyph = GLYPH_S; break;
        case 'T': glyph = GLYPH_T; break;
        case 'U': glyph = GLYPH_U; break;
        case 'Y': glyph = GLYPH_Y; break;
        case '_': glyph = GLYPH_UNDERSCORE; break;
        default: break; /* space and unmapped chars render as blank */
    }
    return glyph != NULL ? glyph[row] : 0;
}

static void put_pixel(int x, int y, uint16_t color)
{
    if (x < 0 || x >= LCD_H_RES || y < 0 || y >= LCD_V_RES) {
        return;
    }
    const size_t offset = ((size_t)y * LCD_H_RES + (size_t)x) * 2U;
    s_framebuffer[offset] = (uint8_t)(color >> 8);
    s_framebuffer[offset + 1U] = (uint8_t)(color & 0xFFU);
}

static void fill_framebuffer(uint16_t color)
{
    const uint8_t hi = (uint8_t)(color >> 8);
    const uint8_t lo = (uint8_t)(color & 0xFFU);
    for (size_t i = 0; i < (size_t)LCD_H_RES * LCD_V_RES; ++i) {
        s_framebuffer[i * 2U] = hi;
        s_framebuffer[i * 2U + 1U] = lo;
    }
}

bool lcd_demo_init(void)
{
    spi_bus_config_t bus_config = {
        .sclk_io_num = LCD_SCLK,
        .mosi_io_num = LCD_MOSI,
        .miso_io_num = -1,
        .max_transfer_sz = LCD_H_RES * LCD_V_RES * 2 + 8,
    };
    esp_err_t result =
        spi_bus_initialize(SPI2_HOST, &bus_config, SPI_DMA_CH_AUTO);
    if (result != ESP_OK) {
        return false;
    }

    esp_lcd_panel_io_spi_config_t io_config = {
        .dc_gpio_num = LCD_DC,
        .cs_gpio_num = LCD_CS,
        .pclk_hz = LCD_SPI_FREQ_HZ,
        .lcd_cmd_bits = LCD_CMD_BITS,
        .lcd_param_bits = LCD_PARAM_BITS,
        .spi_mode = 0,
        .trans_queue_depth = 10,
    };
    esp_lcd_panel_io_handle_t io = NULL;
    result = esp_lcd_new_panel_io_spi(SPI2_HOST, &io_config, &io);
    if (result != ESP_OK) {
        return false;
    }

    esp_lcd_panel_dev_config_t panel_config = {
        .reset_gpio_num = LCD_RST,
        .color_space = ESP_LCD_COLOR_SPACE_RGB,
        .bits_per_pixel = 16,
    };
    result = esp_lcd_new_panel_st7789(io, &panel_config, &s_panel);
    if (result != ESP_OK) {
        return false;
    }

    if ((result = esp_lcd_panel_reset(s_panel)) != ESP_OK ||
        (result = esp_lcd_panel_init(s_panel)) != ESP_OK ||
        (result = esp_lcd_panel_invert_color(s_panel, true)) != ESP_OK ||
        (result = esp_lcd_panel_disp_on_off(s_panel, true)) != ESP_OK) {
        return false;
    }

    const size_t framebuffer_bytes =
        (size_t)LCD_H_RES * LCD_V_RES * sizeof(uint16_t);
    s_framebuffer = heap_caps_malloc(framebuffer_bytes, MALLOC_CAP_8BIT);
    if (s_framebuffer == NULL) {
        return false;
    }

    fill_framebuffer(COLOR_BLACK);
    return esp_lcd_panel_draw_bitmap(
               s_panel, 0, 0, LCD_H_RES, LCD_V_RES, s_framebuffer) == ESP_OK;
}

esp_err_t lcd_demo_render(const char *text)
{
    if (text == NULL || s_panel == NULL || s_framebuffer == NULL) {
        return ESP_ERR_INVALID_STATE;
    }

    const size_t length = strlen(text);
    const int text_width =
        (int)(length * GLYPH_ADVANCE * GLYPH_SCALE - GLYPH_SCALE);
    const int text_height = GLYPH_HEIGHT * GLYPH_SCALE;
    const int origin_x = (LCD_H_RES - text_width) / 2;
    const int origin_y = (LCD_V_RES - text_height) / 2;

    fill_framebuffer(COLOR_BLACK);

    for (size_t char_index = 0; char_index < length; ++char_index) {
        for (uint8_t row = 0; row < GLYPH_HEIGHT; ++row) {
            const uint8_t bits = glyph_row(text[char_index], row);
            for (uint8_t column = 0; column < GLYPH_WIDTH; ++column) {
                if ((bits & (1U << (GLYPH_WIDTH - 1U - column))) == 0) {
                    continue;
                }
                for (uint8_t dy = 0; dy < GLYPH_SCALE; ++dy) {
                    for (uint8_t dx = 0; dx < GLYPH_SCALE; ++dx) {
                        put_pixel(origin_x +
                                      (int)(char_index * GLYPH_ADVANCE *
                                            GLYPH_SCALE) +
                                      (int)(column * GLYPH_SCALE + dx),
                                  origin_y + (int)(row * GLYPH_SCALE + dy),
                                  COLOR_GREEN);
                    }
                }
            }
        }
    }

    /* White corner pixels make display orientation visible. */
    put_pixel(0, 0, COLOR_WHITE);
    put_pixel(LCD_H_RES - 1, 0, COLOR_WHITE);
    put_pixel(0, LCD_V_RES - 1, COLOR_WHITE);
    put_pixel(LCD_H_RES - 1, LCD_V_RES - 1, COLOR_WHITE);

    return esp_lcd_panel_draw_bitmap(
        s_panel, 0, 0, LCD_H_RES, LCD_V_RES, s_framebuffer);
}
