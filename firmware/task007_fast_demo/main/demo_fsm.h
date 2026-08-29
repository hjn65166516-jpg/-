#pragma once

#include <stdbool.h>
#include <stdint.h>

typedef enum {
    WQ_DEMO_QUEST_SCREEN = 0,
    WQ_DEMO_CAMERA_MODE,
    WQ_DEMO_RECOGNIZING,
    WQ_DEMO_FEEDBACK,
} wq_demo_state_t;

typedef enum {
    WQ_DEMO_ACTION_NONE = 0,
    WQ_DEMO_ACTION_ENTER_CAMERA,
    WQ_DEMO_ACTION_CAPTURE,
    WQ_DEMO_ACTION_RETURN_QUEST,
} wq_demo_action_t;

typedef struct {
    wq_demo_state_t state;
    bool quest_click_pending;
    uint32_t first_click_ms;
    uint32_t state_entered_ms;
} wq_demo_fsm_t;

#define WQ_DOUBLE_CLICK_MIN_MS 80U
#define WQ_DOUBLE_CLICK_MAX_MS 600U
#define WQ_FEEDBACK_HOLD_MS    5000U

void wq_demo_fsm_init(wq_demo_fsm_t *fsm, uint32_t now_ms);
wq_demo_action_t wq_demo_fsm_click(wq_demo_fsm_t *fsm, uint32_t now_ms);
wq_demo_action_t wq_demo_fsm_tick(wq_demo_fsm_t *fsm, uint32_t now_ms);
bool wq_demo_fsm_show_feedback(wq_demo_fsm_t *fsm, uint32_t now_ms);
const char *wq_demo_state_name(wq_demo_state_t state);

