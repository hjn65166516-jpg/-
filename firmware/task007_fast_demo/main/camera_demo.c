#include "camera_demo.h"

#include "esp_camera.h"
#include "esp_timer.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"

/* Accepted GC2145 pin map (tag wonder-quest-hw-camera-accepted). */
#define CAM_PIN_PWDN   -1
#define CAM_PIN_RESET  -1
#define CAM_PIN_XCLK   15
#define CAM_PIN_SIOD   4
#define CAM_PIN_SIOC   5
#define CAM_PIN_D0     11
#define CAM_PIN_D1     9
#define CAM_PIN_D2     8
#define CAM_PIN_D3     10
#define CAM_PIN_D4     12
#define CAM_PIN_D5     18
#define CAM_PIN_D6     17
#define CAM_PIN_D7     16
#define CAM_PIN_VSYNC  6
#define CAM_PIN_HREF   7
#define CAM_PIN_PCLK   13

#define CAM_XCLK_FREQ_HZ      (20 * 1000 * 1000)

static bool s_ready = false;

esp_err_t wq_camera_init(void)
{
    camera_config_t config = {
        .pin_pwdn       = CAM_PIN_PWDN,
        .pin_reset      = CAM_PIN_RESET,
        .pin_xclk       = CAM_PIN_XCLK,
        .pin_sccb_sda   = CAM_PIN_SIOD,
        .pin_sccb_scl   = CAM_PIN_SIOC,
        .pin_d7         = CAM_PIN_D7,
        .pin_d6         = CAM_PIN_D6,
        .pin_d5         = CAM_PIN_D5,
        .pin_d4         = CAM_PIN_D4,
        .pin_d3         = CAM_PIN_D3,
        .pin_d2         = CAM_PIN_D2,
        .pin_d1         = CAM_PIN_D1,
        .pin_d0         = CAM_PIN_D0,
        .pin_vsync      = CAM_PIN_VSYNC,
        .pin_href       = CAM_PIN_HREF,
        .pin_pclk       = CAM_PIN_PCLK,
        .xclk_freq_hz   = CAM_XCLK_FREQ_HZ,
        .ledc_timer     = LEDC_TIMER_0,
        .ledc_channel   = LEDC_CHANNEL_0,
        .pixel_format   = PIXFORMAT_RGB565,
        .frame_size     = FRAMESIZE_240X240,
        .jpeg_quality   = 0,
        .fb_count       = 2,
        .fb_location    = CAMERA_FB_IN_PSRAM,
        .grab_mode      = CAMERA_GRAB_LATEST,
    };

    if (esp_camera_init(&config) != ESP_OK) {
        return ESP_FAIL;
    }

    sensor_t *sensor = esp_camera_sensor_get();
    if (sensor == NULL || sensor->id.PID != WQ_CAMERA_EXPECTED_PID) {
        esp_camera_deinit();
        return ESP_FAIL;
    }

    /* Orientation defaults from the accepted bring-up. */
    sensor->set_vflip(sensor, 0);
    sensor->set_hmirror(sensor, 0);

    /* Accepted GC2145 capture-engine restart: without it the sensor
     * enumerates but never streams (esp_camera_fb_get would time out). */
    if (sensor->set_reg == NULL) {
        esp_camera_deinit();
        return ESP_FAIL;
    }
    sensor->set_reg(sensor, 0xfe, 0xff, 0x00);
    vTaskDelay(pdMS_TO_TICKS(20));
    sensor->set_reg(sensor, 0xfe, 0xff, 0x10);
    vTaskDelay(pdMS_TO_TICKS(20));

    s_ready = true;
    return ESP_OK;
}

bool wq_camera_is_ready(void)
{
    return s_ready;
}

wq_capture_status_t wq_camera_capture_one(
    wq_frame_meta_t *meta, wq_camera_frame_visitor_t visitor, void *context)
{
    if (!s_ready) {
        return WQ_CAPTURE_TIMEOUT;
    }

    /* The accepted esp32-camera component bounds this wait internally
     * (4 s); a stalled sensor still fails closed with a NULL frame. */
    const int64_t capture_started_us = esp_timer_get_time();
    camera_fb_t *fb = esp_camera_fb_get();
    const int64_t capture_elapsed_us =
        esp_timer_get_time() - capture_started_us;
    if (fb == NULL) {
        return WQ_CAPTURE_TIMEOUT;
    }

    if (fb->len == 0) {
        esp_camera_fb_return(fb);
        return WQ_CAPTURE_EMPTY;
    }

    /* Never interpret two-byte YUV or another same-sized payload as RGB565.
     * The visitor is the only path to preview, diagnostics, and verifier. */
    if (fb->format != PIXFORMAT_RGB565) {
        esp_camera_fb_return(fb);
        return WQ_CAPTURE_FORMAT_MISMATCH;
    }

    meta->width = fb->width;
    meta->height = fb->height;
    meta->len = fb->len;
    meta->capture_us = capture_elapsed_us > UINT32_MAX
                           ? UINT32_MAX
                           : (uint32_t)capture_elapsed_us;

    /* The verifier executes synchronously while the driver owns a valid
     * framebuffer. It receives a const view and cannot retain ownership. */
    visitor(fb->buf, fb->len, fb->width, fb->height, context);

    /* Exactly one return on every successful acquisition path. */
    esp_camera_fb_return(fb);
    return WQ_CAPTURE_OK;
}
