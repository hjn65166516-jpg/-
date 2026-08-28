/*
 * world_ui.h  —  Wonder Quest World Growth UI
 *
 * Presentation-layer only. This module does NOT own LCD hardware
 * initialisation. The caller (task007 main or equivalent) initialises the
 * ST7789 panel and allocates the framebuffer, then passes both handles here.
 *
 * Authority boundary:
 *   - world_ui NEVER decides quest success, ADD_TREE, reward counts, or
 *     game state. It renders only what the Application layer instructs it to.
 *   - world_ui_trigger_growth() is non-blocking: it posts to the UI task
 *     queue and returns immediately so the main serial-RX loop is unaffected.
 *
 * Concurrent model:
 *   - world_ui_task runs at FreeRTOS priority WQ_UI_TASK_PRIORITY (3).
 *   - The main task (priority 5) posts a trigger_msg to s_ui_queue and
 *     continues reading serial input without stalling.
 *   - All draw calls and vTaskDelay are confined to world_ui_task.
 *   - world_ui_show_quest() is synchronous but completes in one panel draw
 *     (~23 ms at 40 MHz SPI) and is called only on quest-start transitions.
 */
#pragma once

#include <stdbool.h>
#include <stdint.h>

#include "esp_lcd_panel_ops.h"

#ifdef __cplusplus
extern "C" {
#endif

/* ── Init ──────────────────────────────────────────────────────────────── */

/*
 * Attach world_ui to an already-initialised LCD panel and framebuffer.
 *
 *   panel       : accepted ST7789 panel handle (caller owns hardware init).
 *   framebuffer : caller-owned RGB565 buffer, exactly 240*240*2 = 115200 B.
 *
 * Creates the internal FreeRTOS UI task and trigger queue.
 * Returns false on NULL arguments or task-creation failure.
 * Must be called once before any other world_ui function.
 */
bool world_ui_init(esp_lcd_panel_handle_t panel, uint8_t *framebuffer);

/* ── Quest presentation ─────────────────────────────────────────────────── */

/*
 * Render the quest prompt screen ("FIND GREEN").
 * Synchronous: returns after a single panel draw (~23 ms).
 * Safe to call from the main task.
 */
void world_ui_show_quest(void);

/* ── Growth animation trigger (non-blocking) ────────────────────────────── */

/*
 * Post a growth-animation request to the UI task queue.
 * Returns immediately; does NOT block the caller.
 *
 * growth_level : opaque UI growth level passed from the Application layer.
 *                Phase-1 demo: always pass 1.
 *                Future: caller defines semantics; world_ui uses it only
 *                as a display hint.
 *
 * If the UI task is already animating, the new trigger is queued and will
 * run after the current animation completes.
 */
void world_ui_trigger_growth(uint8_t growth_level);

/* ── Synchronous helpers ─────────────────────────────────────────────────── */

/*
 * Immediately render the settled GROWN state without animation.
 * Useful for display recovery after reset. Synchronous (~23 ms).
 */
void world_ui_show_grown_state(uint8_t growth_level);

/* Blank the screen to IDLE (black). Synchronous (~23 ms). */
void world_ui_idle(void);

#ifdef __cplusplus
}
#endif
