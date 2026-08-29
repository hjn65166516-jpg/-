#include <assert.h>
#include <stdio.h>

#include "demo_fsm.h"

int main(void)
{
    wq_demo_fsm_t fsm;
    wq_demo_fsm_init(&fsm, 1000);
    assert(fsm.state == WQ_DEMO_QUEST_SCREEN);

    assert(wq_demo_fsm_click(&fsm, 1100) == WQ_DEMO_ACTION_NONE);
    assert(wq_demo_fsm_click(&fsm, 1300) == WQ_DEMO_ACTION_ENTER_CAMERA);
    assert(fsm.state == WQ_DEMO_CAMERA_MODE);

    assert(wq_demo_fsm_click(&fsm, 2000) == WQ_DEMO_ACTION_CAPTURE);
    assert(fsm.state == WQ_DEMO_RECOGNIZING);
    assert(wq_demo_fsm_click(&fsm, 2100) == WQ_DEMO_ACTION_NONE);
    assert(wq_demo_fsm_show_feedback(&fsm, 2200));
    assert(fsm.state == WQ_DEMO_FEEDBACK);
    assert(wq_demo_fsm_tick(&fsm, 7199) == WQ_DEMO_ACTION_NONE);
    assert(wq_demo_fsm_tick(&fsm, 7200) == WQ_DEMO_ACTION_RETURN_QUEST);

    /* One click expires without entering the camera. */
    assert(wq_demo_fsm_click(&fsm, 8000) == WQ_DEMO_ACTION_NONE);
    assert(wq_demo_fsm_tick(&fsm, 8601) == WQ_DEMO_ACTION_NONE);
    assert(fsm.state == WQ_DEMO_QUEST_SCREEN);
    assert(!fsm.quest_click_pending);

    /* Too-fast electrical duplication does not count as a double click. */
    assert(wq_demo_fsm_click(&fsm, 9000) == WQ_DEMO_ACTION_NONE);
    assert(wq_demo_fsm_click(&fsm, 9050) == WQ_DEMO_ACTION_NONE);
    assert(fsm.state == WQ_DEMO_QUEST_SCREEN);
    assert(wq_demo_fsm_click(&fsm, 9250) == WQ_DEMO_ACTION_ENTER_CAMERA);

    puts("demo_fsm_test: PASS");
    return 0;
}
