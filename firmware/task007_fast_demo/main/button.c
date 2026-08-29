#include "button.h"

#include "driver/gpio.h"

/* Debounce / re-arm budgets in loop samples. The main loop polls this
 * module every ~10-15 ms when the serial input is idle, so these windows
 * land inside the 30-50 ms acceptance band. */
#define WQ_BUTTON_IDLE_SAMPLES     3 /* stable HIGH before first arming */
#define WQ_BUTTON_DEBOUNCE_SAMPLES 4 /* stable LOW  -> one press event */
#define WQ_BUTTON_RELEASE_SAMPLES  3 /* stable HIGH -> re-arm */

esp_err_t wq_button_init(wq_button_t *button)
{
    button->press_count = 0;
    button->state = WQ_BUTTON_WAIT_IDLE;
    button->idle_streak = 0;
    button->low_streak = 0;
    button->high_streak = 0;
    button->raw_level = -1;

    const gpio_config_t config = {
        .pin_bit_mask = 1ULL << WQ_BUTTON_GPIO,
        .mode = GPIO_MODE_INPUT,
        .pull_up_en = GPIO_PULLUP_ENABLE,
        .pull_down_en = GPIO_PULLDOWN_DISABLE,
        .intr_type = GPIO_INTR_DISABLE, /* polled, never interrupt-driven */
    };
    const esp_err_t result = gpio_config(&config);
    button->ready = (result == ESP_OK);
    return result;
}

bool wq_button_poll(wq_button_t *button)
{
    if (!button->ready) {
        return false;
    }

    const int level = gpio_get_level(WQ_BUTTON_GPIO); /* 0 = pressed */
    button->raw_level = level;

    switch (button->state) {
        case WQ_BUTTON_WAIT_IDLE:
            /* No event can ever fire until the pin has been observed stable
             * HIGH: boot-time settling or a pin held LOW at startup can
             * never masquerade as a press. */
            if (level == 1) {
                if (++button->idle_streak >= WQ_BUTTON_IDLE_SAMPLES) {
                    button->idle_streak = 0;
                    button->state = WQ_BUTTON_ARMED;
                }
            } else {
                button->idle_streak = 0;
            }
            return false;

        case WQ_BUTTON_ARMED:
            if (level == 0) {
                if (++button->low_streak >= WQ_BUTTON_DEBOUNCE_SAMPLES) {
                    button->low_streak = 0;
                    button->state = WQ_BUTTON_HELD;
                    button->press_count++;
                    return true;
                }
            } else {
                button->low_streak = 0;
            }
            return false;

        case WQ_BUTTON_HELD:
            if (level == 1) {
                if (++button->high_streak >= WQ_BUTTON_RELEASE_SAMPLES) {
                    button->high_streak = 0;
                    button->state = WQ_BUTTON_ARMED;
                }
            } else {
                button->high_streak = 0;
            }
            return false;
    }
    return false;
}
