/*
 * world_ui.c  —  Wonder Quest World Growth UI
 *
 * Presentation layer for the ST7789 240×240 screen.
 * Owns zero hardware: all SPI/panel initialisation is done by the caller.
 * Receives esp_lcd_panel_handle_t + framebuffer pointer via world_ui_init().
 *
 * Concurrent model
 * ─────────────────
 *  app_main task  (priority 5)
 *    ├─ serial fgets / protocol parse loop (never blocked by UI)
 *    ├─ world_ui_show_quest()        — sync, one panel push (~23 ms)
 *    └─ world_ui_trigger_growth(n)   — xQueueSend, returns immediately
 *
 *  world_ui_task  (priority WQ_UI_TASK_PRIORITY = 3)
 *    ├─ xQueueReceive (blocks while idle)
 *    └─ run_growth_animation()  — vTaskDelay between frames, ~2.4 s total
 *
 * The main task is never stalled by the animation. FreeRTOS preempts
 * world_ui_task whenever the higher-priority serial task needs the CPU.
 *
 * Drawing
 * ───────
 * All primitives write into s_fb (the caller-provided framebuffer) then
 * flush with esp_lcd_panel_draw_bitmap(). No second framebuffer is allocated.
 * fill_circle() uses integer Pythagorean distance; no <math.h> dependency.
 */

#include "world_ui.h"
#include "world_ui_cjk.h"

#include <string.h>
#include <stdint.h>
#include <stdbool.h>

#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "freertos/queue.h"
#include "esp_lcd_panel_ops.h"

/* ── Constants ──────────────────────────────────────────────────────────── */

#define LCD_W  240
#define LCD_H  240

/* FreeRTOS UI task */
#define WQ_UI_TASK_PRIORITY   3
#define WQ_UI_TASK_STACK_WDS  2048
#define WQ_UI_QUEUE_DEPTH     4

/* Layout anchors */
#define TREE_BASE_X   120       /* horizontal centre */
#define TREE_BASE_Y   173       /* y of ground surface (tree trunk bottom) */
#define GROUND_TOP_Y  173
#define GROUND_BOT_Y  187
#define TEXT_LINE1_Y  194       /* y-start of first text line */
#define TEXT_LINE2_Y  214       /* y-start of second text line */

/* RGB565 palette */
#define COLOR_BLACK     0x0000u
#define COLOR_GREEN     0x07E0u  /* bright green — matches existing lcd_demo */
#define COLOR_TRUNK     0x6204u  /* dark brown   R=12 G=16 B=4 */
#define COLOR_GROUND    0x0320u  /* dark grass green */
#define COLOR_PARTICLE  0xFFE0u  /* warm yellow */
#define COLOR_WHITE     0xFFFFu

/* Animation timing (ms) */
#define T_FLASH_MS       50
#define T_CONFIRM_MS    250
#define T_STAGE1_MS     200
#define T_STAGE2A_MS    200
#define T_STAGE2B_MS    200
#define T_STAGE3A_MS    250
#define T_STAGE3B_MS    250
#define T_STAGE4_MS     300
#define T_SPARK_MS      130
#define T_SETTLE_MS     200

/* ── Module state ───────────────────────────────────────────────────────── */

static esp_lcd_panel_handle_t s_panel      = NULL;
static uint8_t               *s_fb         = NULL;
static QueueHandle_t          s_ui_queue   = NULL;
static TaskHandle_t           s_ui_task    = NULL;

typedef struct {
    uint8_t growth_level;
} ui_trigger_t;

/* ── Low-level framebuffer primitives ───────────────────────────────────── */

static inline void put_pixel(int x, int y, uint16_t color)
{
    if ((unsigned)x >= LCD_W || (unsigned)y >= LCD_H) {
        return;
    }
    size_t off   = ((size_t)y * LCD_W + (size_t)x) * 2u;
    s_fb[off]    = (uint8_t)(color >> 8);
    s_fb[off+1u] = (uint8_t)(color & 0xFFu);
}

static void fill_fb(uint16_t color)
{
    uint8_t hi = (uint8_t)(color >> 8);
    uint8_t lo = (uint8_t)(color & 0xFFu);
    for (size_t i = 0; i < (size_t)LCD_W * LCD_H; ++i) {
        s_fb[i*2u]   = hi;
        s_fb[i*2u+1u] = lo;
    }
}

static void fill_rect(int x1, int y1, int x2, int y2, uint16_t color)
{
    if (x1 > x2) { int t = x1; x1 = x2; x2 = t; }
    if (y1 > y2) { int t = y1; y1 = y2; y2 = t; }
    for (int y = y1; y <= y2; ++y) {
        for (int x = x1; x <= x2; ++x) {
            put_pixel(x, y, color);
        }
    }
}

/* Integer-only filled circle (no <math.h>). */
static void fill_circle(int cx, int cy, int r, uint16_t color)
{
    int r2 = r * r;
    for (int dy = -r; dy <= r; ++dy) {
        int dx = 0;
        while ((dx+1)*(dx+1) + dy*dy <= r2) {
            ++dx;
        }
        fill_rect(cx - dx, cy + dy, cx + dx, cy + dy, color);
    }
}

static void push_frame(void)
{
    esp_lcd_panel_draw_bitmap(s_panel, 0, 0, LCD_W, LCD_H, s_fb);
}

/* ── 5×7 ASCII font (minimal set for "FOUND GREEN" / "FOREST GREW") ────── */

#define GLYPH_W   5
#define GLYPH_H7  7
#define GLYPH_ADV 6    /* advance per char in pixels (pre-scale) */
#define GLYPH_SCL 2    /* pixel scale factor */

static uint8_t ascii_glyph_row(char c, uint8_t row)
{
    static const uint8_t D[7] = {0x1E,0x11,0x11,0x11,0x11,0x11,0x1E};
    static const uint8_t E[7] = {0x1F,0x10,0x10,0x1E,0x10,0x10,0x1F};
    static const uint8_t F[7] = {0x1F,0x10,0x10,0x1E,0x10,0x10,0x10};
    static const uint8_t G[7] = {0x0F,0x10,0x10,0x17,0x11,0x11,0x0F};
    static const uint8_t N[7] = {0x11,0x19,0x15,0x13,0x11,0x11,0x11};
    static const uint8_t O[7] = {0x0E,0x11,0x11,0x11,0x11,0x11,0x0E};
    static const uint8_t R[7] = {0x1E,0x11,0x11,0x1E,0x14,0x12,0x11};
    static const uint8_t S[7] = {0x0F,0x10,0x10,0x0E,0x01,0x01,0x1E};
    static const uint8_t T[7] = {0x1F,0x04,0x04,0x04,0x04,0x04,0x04};
    static const uint8_t U[7] = {0x11,0x11,0x11,0x11,0x11,0x11,0x0E};
    static const uint8_t W[7] = {0x11,0x11,0x11,0x15,0x15,0x0A,0x0A};
    static const uint8_t I[7] = {0x0E,0x04,0x04,0x04,0x04,0x04,0x0E};
    static const uint8_t EX[7]= {0x04,0x04,0x04,0x04,0x04,0x00,0x04};/* ! */
    const uint8_t *g = NULL;
    switch (c) {
        case 'D': g=D; break; case 'E': g=E; break; case 'F': g=F; break;
        case 'G': g=G; break; case 'I': g=I; break; case 'N': g=N; break;
        case 'O': g=O; break; case 'R': g=R; break; case 'S': g=S; break;
        case 'T': g=T; break; case 'U': g=U; break; case 'W': g=W; break;
        case '!': g=EX; break;
        default:  break; /* space / unmapped → blank */
    }
    return (g != NULL) ? g[row] : 0u;
}

/* Draw a single ASCII string centred horizontally at y (pre-scale coords). */
static void draw_ascii_centred(const char *text, int y_top, uint16_t color)
{
    size_t len = strlen(text);
    int total_w = (int)(len * GLYPH_ADV * GLYPH_SCL) - GLYPH_SCL;
    int ox = (LCD_W - total_w) / 2;

    for (size_t ci = 0; ci < len; ++ci) {
        for (uint8_t row = 0; row < GLYPH_H7; ++row) {
            uint8_t bits = ascii_glyph_row(text[ci], row);
            for (uint8_t col = 0; col < GLYPH_W; ++col) {
                if ((bits & (0x10u >> col)) == 0u) {
                    continue;
                }
                for (int dy = 0; dy < GLYPH_SCL; ++dy) {
                    for (int dx = 0; dx < GLYPH_SCL; ++dx) {
                        put_pixel(
                            ox + (int)(ci * GLYPH_ADV * GLYPH_SCL
                                       + col * GLYPH_SCL + dx),
                            y_top + row * GLYPH_SCL + dy,
                            color);
                    }
                }
            }
        }
    }
}

/* ── CJK 1bpp bitmap renderer ───────────────────────────────────────────── */

/*
 * Render a 1bpp row-major bitmap (MSB-first) centred horizontally at y_top.
 * bmp_w / bmp_h are the rendered pixel dimensions (from world_ui_cjk.h).
 * row_bytes = (bmp_w + 7) / 8.
 */
static void draw_cjk_bitmap(const uint8_t *bmp,
                             int bmp_w, int bmp_h, int row_bytes,
                             int y_top, uint16_t color)
{
    int x_off = (LCD_W - bmp_w) / 2;
    for (int row = 0; row < bmp_h; ++row) {
        for (int col = 0; col < bmp_w; ++col) {
            int byte_idx = row * row_bytes + col / 8;
            int bit_mask = 0x80 >> (col % 8);
            if (bmp[byte_idx] & bit_mask) {
                put_pixel(x_off + col, y_top + row, color);
            }
        }
    }
}

/* ── Scene drawing helpers ──────────────────────────────────────────────── */

static void draw_ground(void)
{
    fill_rect(0, GROUND_TOP_Y, LCD_W - 1, GROUND_BOT_Y, COLOR_GROUND);
}

/*
 * Draw a tree stage defined by trunk and crown dimensions.
 * trunk_w : trunk width in pixels
 * trunk_h : trunk height in pixels (grows upward from TREE_BASE_Y)
 * crown_r : crown circle radius in pixels
 */
static void draw_tree_stage(int trunk_w, int trunk_h, int crown_r)
{
    /* Trunk: centred on TREE_BASE_X, growing upward */
    int tx = TREE_BASE_X - trunk_w / 2;
    fill_rect(tx, TREE_BASE_Y - trunk_h, tx + trunk_w - 1,
              TREE_BASE_Y - 1, COLOR_TRUNK);

    /* Crown: overlaps trunk top by ~40% of radius for natural look */
    int crown_cy = TREE_BASE_Y - trunk_h - (crown_r * 3 / 5);
    fill_circle(TREE_BASE_X, crown_cy, crown_r, COLOR_GREEN);
}

/*
 * Deterministic particle positions (compile-time constants).
 * Offsets are relative to the final crown centre (stage-4).
 * Two interleaved sets to create a simple shimmer on alternating frames.
 */
#define N_PARTICLES 20
static const int8_t PDXS[N_PARTICLES] = {
    -30,-15,  5, 20, 35, 38, 32, 18,-12,-28,
    -38,-35,-22,  8, 25, 40,-40, 15,-18, 30
};
static const int8_t PDYS[N_PARTICLES] = {
    -35,-40,-38,-32,-20, -5, 15, 22, 25, 18,
      2,-18,-42,-45,-38,-12,  8, 30, 35, 25
};

/* crown_cy for stage-4 tree (trunk_h=48, crown_r=34):
 *   crown_cy = TREE_BASE_Y - 48 - (34*3/5) = 173 - 48 - 20 = 105  */
#define FINAL_CROWN_CY  105

static void draw_particles(int frame_parity)
{
    int start = frame_parity ? N_PARTICLES / 2 : 0;
    for (int i = start; i < start + N_PARTICLES / 2; ++i) {
        int px = TREE_BASE_X  + PDXS[i];
        int py = FINAL_CROWN_CY + PDYS[i];
        fill_rect(px, py, px + 1, py + 1, COLOR_PARTICLE);
    }
}

static void draw_success_text(void)
{
    draw_cjk_bitmap(wq_cjk_line1_bitmap,
                    WQ_CJK_LINE1_W, WQ_CJK_LINE1_H, WQ_CJK_LINE1_ROW_BYTES,
                    TEXT_LINE1_Y, COLOR_WHITE);
    draw_cjk_bitmap(wq_cjk_line2_bitmap,
                    WQ_CJK_LINE2_W, WQ_CJK_LINE2_H, WQ_CJK_LINE2_ROW_BYTES,
                    TEXT_LINE2_Y, COLOR_WHITE);
}

/* Rebuild full scene: sky + ground + tree + text (no particles). */
static void draw_scene(int trunk_w, int trunk_h, int crown_r, bool with_text)
{
    fill_fb(COLOR_BLACK);
    draw_ground();
    if (trunk_h > 0) {
        draw_tree_stage(trunk_w, trunk_h, crown_r);
    }
    if (with_text) {
        draw_success_text();
    }
}

/* ── Growth animation (runs in world_ui_task) ───────────────────────────── */

static void run_growth_animation(uint8_t growth_level)
{
    (void)growth_level; /* reserved for future multi-tree layout */

    /* ── Frame 0: full-screen green flash (success confirmation) ── */
    fill_fb(COLOR_GREEN);
    push_frame();
    vTaskDelay(pdMS_TO_TICKS(T_FLASH_MS));

    /* ── Frame 1: sky + ground + SUCCESS TEXT (0–300ms total) ────── */
    /* Text appears HERE, not at the end, so confirmation is immediate. */
    draw_scene(0, 0, 0, true);
    push_frame();
    vTaskDelay(pdMS_TO_TICKS(T_CONFIRM_MS));

    /* ── Frame 2: Stage 1 — seedling 🌱 ─────────────────────────── */
    draw_scene(4, 8, 8, true);
    push_frame();
    vTaskDelay(pdMS_TO_TICKS(T_STAGE1_MS));

    /* ── Frames 3–4: Stage 2 — sapling 🌿 ───────────────────────── */
    draw_scene(5, 15, 13, true);
    push_frame();
    vTaskDelay(pdMS_TO_TICKS(T_STAGE2A_MS));

    draw_scene(6, 20, 16, true);
    push_frame();
    vTaskDelay(pdMS_TO_TICKS(T_STAGE2B_MS));

    /* ── Frames 5–6: Stage 3 — young tree ────────────────────────── */
    draw_scene(8, 30, 22, true);
    push_frame();
    vTaskDelay(pdMS_TO_TICKS(T_STAGE3A_MS));

    draw_scene(8, 36, 27, true);
    push_frame();
    vTaskDelay(pdMS_TO_TICKS(T_STAGE3B_MS));

    /* ── Frame 7: Stage 4 — full tree 🌳 ────────────────────────── */
    draw_scene(10, 48, 34, true);
    push_frame();
    vTaskDelay(pdMS_TO_TICKS(T_STAGE4_MS));

    /* ── Frames 8–10: sparkle burst (3 frames, alternating sets) ── */
    for (int p = 0; p < 3; ++p) {
        draw_scene(10, 48, 34, true);
        draw_particles(p & 1);
        push_frame();
        vTaskDelay(pdMS_TO_TICKS(T_SPARK_MS));
    }

    /* ── Frame 11: settled final state (no particles) ────────────── */
    draw_scene(10, 48, 34, true);
    push_frame();
    /* No delay: this is the resting GROWN state. Task blocks on queue. */
}

/* ── FreeRTOS UI task ───────────────────────────────────────────────────── */

static void world_ui_task_fn(void *arg)
{
    (void)arg;
    ui_trigger_t msg;
    for (;;) {
        if (xQueueReceive(s_ui_queue, &msg, portMAX_DELAY) == pdTRUE) {
            run_growth_animation(msg.growth_level);
        }
    }
}

/* ── Public API ─────────────────────────────────────────────────────────── */

bool world_ui_init(esp_lcd_panel_handle_t panel, uint8_t *framebuffer)
{
    if (panel == NULL || framebuffer == NULL) {
        return false;
    }
    s_panel = panel;
    s_fb    = framebuffer;

    s_ui_queue = xQueueCreate(WQ_UI_QUEUE_DEPTH, sizeof(ui_trigger_t));
    if (s_ui_queue == NULL) {
        return false;
    }

    BaseType_t rc = xTaskCreate(
        world_ui_task_fn, "wq_ui",
        WQ_UI_TASK_STACK_WDS, NULL,
        WQ_UI_TASK_PRIORITY, &s_ui_task);
    if (rc != pdPASS) {
        vQueueDelete(s_ui_queue);
        s_ui_queue = NULL;
        return false;
    }

    /* Start in IDLE (blank screen). */
    fill_fb(COLOR_BLACK);
    push_frame();
    return true;
}

void world_ui_show_quest(void)
{
    if (s_panel == NULL) {
        return;
    }
    /* Green text "FIND GREEN" on black — matches existing lcd_demo style. */
    fill_fb(COLOR_BLACK);
    draw_ascii_centred("FIND GREEN", (LCD_H - GLYPH_H7 * GLYPH_SCL) / 2,
                       COLOR_GREEN);
    push_frame();
}

void world_ui_trigger_growth(uint8_t growth_level)
{
    if (s_ui_queue == NULL) {
        return;
    }
    ui_trigger_t msg = { .growth_level = growth_level };
    /* Non-blocking send: if queue is full (unlikely), drop silently.
     * The caller's serial loop must not be stalled here. */
    xQueueSend(s_ui_queue, &msg, 0);
}

void world_ui_show_grown_state(uint8_t growth_level)
{
    (void)growth_level;
    if (s_panel == NULL) {
        return;
    }
    draw_scene(10, 48, 34, true);
    push_frame();
}

void world_ui_idle(void)
{
    if (s_panel == NULL) {
        return;
    }
    fill_fb(COLOR_BLACK);
    push_frame();
}
