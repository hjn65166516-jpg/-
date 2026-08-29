/*
 * Build-proof stub for world_growth component.
 * Exercises every public symbol from world_ui.h to confirm the header
 * and implementation compile cleanly against ESP-IDF 5.5.4 / esp32s3.
 * This file is NOT part of firmware/task007_fast_demo.
 */
#include "world_ui.h"

void app_main(void)
{
    /* world_ui_init: pass NULL handles — we are testing compilation only,
     * not runtime behaviour. The function returns false on NULL, which
     * is the defined contract. */
    bool ok = world_ui_init(NULL, NULL);
    (void)ok;

    world_ui_show_quest();
    world_ui_trigger_growth(1);
    world_ui_show_grown_state(1);
    world_ui_idle();
}
