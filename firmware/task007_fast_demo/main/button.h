/*
 * TASK-007 GPIO1 button probe (DEV/DEMO under DEC-015).
 *
 * Safe active-low momentary button validation only: GPIO1 with internal
 * pull-up, idle HIGH, pressed LOW. The button is wired GPIO1 -> momentary
 * switch -> GND. No camera, no quest logic, no hardware actuation: this
 * module only counts validated presses.
 */
#pragma once

#include <stdbool.h>
#include <stdint.h>

#include "esp_err.h"

#define WQ_BUTTON_GPIO 1

typedef enum {
    WQ_BUTTON_WAIT_IDLE = 0, /* pin not yet confirmed idle HIGH */
    WQ_BUTTON_ARMED,         /* waiting for a validated press */
    WQ_BUTTON_HELD,          /* press emitted; release required to re-arm */
} wq_button_state_t;

typedef struct {
    bool ready;         /* GPIO configured successfully */
    uint32_t press_count;
    wq_button_state_t state;
    uint8_t idle_streak; /* consecutive HIGH samples before first arming */
    uint8_t low_streak;  /* consecutive pressed samples (debounce) */
    uint8_t high_streak; /* consecutive released samples (re-arm) */
    int raw_level;       /* last sampled GPIO level; diagnostic only */
} wq_button_t;

/* Configure GPIO1 as input with pull-up. Never touches any other pin. */
esp_err_t wq_button_init(wq_button_t *button);

/*
 * Call repeatedly from the main loop. Returns true exactly once per
 * validated press:
 *   - the pin must first be observed stable HIGH (idle) before arming, so
 *     boot-time pin settling can never emit a false event;
 *   - press = level LOW stable for WQ_BUTTON_DEBOUNCE_SAMPLES (~40 ms);
 *   - one event per physical press;
 *   - re-arming requires a stable release; a held or stuck button can
 *     never produce repeat events.
 * Fully polled: no ISR, no allocation, never blocks the serial loop.
 */
bool wq_button_poll(wq_button_t *button);
