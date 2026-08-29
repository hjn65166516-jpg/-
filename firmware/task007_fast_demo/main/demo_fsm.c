#include "demo_fsm.h"

#include <stddef.h>

static uint32_t elapsed_ms(uint32_t now_ms, uint32_t started_ms)
{
    return now_ms - started_ms;
}

void wq_demo_fsm_init(wq_demo_fsm_t *fsm, uint32_t now_ms)
{
    if (fsm == NULL) {
        return;
    }
    *fsm = (wq_demo_fsm_t){
        .state = WQ_DEMO_QUEST_SCREEN,
        .state_entered_ms = now_ms,
    };
}

wq_demo_action_t wq_demo_fsm_click(wq_demo_fsm_t *fsm, uint32_t now_ms)
{
    if (fsm == NULL) {
        return WQ_DEMO_ACTION_NONE;
    }

    switch (fsm->state) {
        case WQ_DEMO_QUEST_SCREEN:
            if (fsm->quest_click_pending) {
                const uint32_t elapsed = elapsed_ms(now_ms, fsm->first_click_ms);
                if (elapsed >= WQ_DOUBLE_CLICK_MIN_MS &&
                    elapsed <= WQ_DOUBLE_CLICK_MAX_MS) {
                    fsm->quest_click_pending = false;
                    fsm->state = WQ_DEMO_CAMERA_MODE;
                    fsm->state_entered_ms = now_ms;
                    return WQ_DEMO_ACTION_ENTER_CAMERA;
                }
            }
            fsm->quest_click_pending = true;
            fsm->first_click_ms = now_ms;
            return WQ_DEMO_ACTION_NONE;

        case WQ_DEMO_CAMERA_MODE:
            fsm->state = WQ_DEMO_RECOGNIZING;
            fsm->state_entered_ms = now_ms;
            return WQ_DEMO_ACTION_CAPTURE;

        case WQ_DEMO_RECOGNIZING:
            return WQ_DEMO_ACTION_NONE;

        case WQ_DEMO_FEEDBACK:
            fsm->state = WQ_DEMO_QUEST_SCREEN;
            fsm->quest_click_pending = false;
            fsm->state_entered_ms = now_ms;
            return WQ_DEMO_ACTION_RETURN_QUEST;
    }
    return WQ_DEMO_ACTION_NONE;
}

wq_demo_action_t wq_demo_fsm_tick(wq_demo_fsm_t *fsm, uint32_t now_ms)
{
    if (fsm == NULL) {
        return WQ_DEMO_ACTION_NONE;
    }
    if (fsm->state == WQ_DEMO_QUEST_SCREEN && fsm->quest_click_pending &&
        elapsed_ms(now_ms, fsm->first_click_ms) > WQ_DOUBLE_CLICK_MAX_MS) {
        fsm->quest_click_pending = false;
    }
    if (fsm->state == WQ_DEMO_FEEDBACK &&
        elapsed_ms(now_ms, fsm->state_entered_ms) >= WQ_FEEDBACK_HOLD_MS) {
        fsm->state = WQ_DEMO_QUEST_SCREEN;
        fsm->quest_click_pending = false;
        fsm->state_entered_ms = now_ms;
        return WQ_DEMO_ACTION_RETURN_QUEST;
    }
    return WQ_DEMO_ACTION_NONE;
}

bool wq_demo_fsm_show_feedback(wq_demo_fsm_t *fsm, uint32_t now_ms)
{
    if (fsm == NULL || fsm->state != WQ_DEMO_RECOGNIZING) {
        return false;
    }
    fsm->state = WQ_DEMO_FEEDBACK;
    fsm->state_entered_ms = now_ms;
    return true;
}

const char *wq_demo_state_name(wq_demo_state_t state)
{
    switch (state) {
        case WQ_DEMO_QUEST_SCREEN:
            return "QUEST_SCREEN";
        case WQ_DEMO_CAMERA_MODE:
            return "CAMERA_MODE";
        case WQ_DEMO_RECOGNIZING:
            return "RECOGNIZING";
        case WQ_DEMO_FEEDBACK:
            return "FEEDBACK";
    }
    return "INVALID";
}

