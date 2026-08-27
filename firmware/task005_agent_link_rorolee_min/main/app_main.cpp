#include <atomic>
#include <cstddef>
#include <cstdint>
#include <cstring>

#include "agent_link.h"
#include "agent_link_io.h"
#include "agent_link_transport.h"
#include "esp_err.h"
#include "esp_log.h"
#include "esp_system.h"
#include "freertos/FreeRTOS.h"
#include "freertos/queue.h"
#include "freertos/task.h"

namespace {

constexpr char kTag[] = "task005";
constexpr char kDeviceName[] = "WonderQuest-T005";
constexpr char kPingEndpointId[] = "ping";
constexpr char kPingKind[] = "test.ping";
constexpr char kPingDescription[] =
    "TASK-005 transport test command; no physical actuator";
constexpr char kPingDisplayName[] = "APP_PING";
constexpr char kDeviceHello[] = "DEVICE_HELLO";
constexpr char kAppPing[] = "APP_PING";
constexpr char kDevicePong[] = "DEVICE_PONG";

constexpr TickType_t kHelloDelay = pdMS_TO_TICKS(3000);
constexpr TickType_t kStabilityLogPeriod = pdMS_TO_TICKS(30000);

QueueHandle_t s_pong_queue = nullptr;
TaskHandle_t s_hello_task = nullptr;
std::atomic_bool s_ping_queued{false};
agent_link_io_desc_t s_ping_endpoint = {};

const char* StateName(agent_state_t state) {
    switch (state) {
        case AGENT_STATE_DISCONNECTED:
            return "DISCONNECTED";
        case AGENT_STATE_CONNECTED:
            return "CONNECTED";
        case AGENT_STATE_READY:
            return "READY";
        default:
            return "UNKNOWN";
    }
}

void LogSendResult(const char* semantic_name, esp_err_t result) {
    ESP_LOGI(kTag, "%s one-shot send result: %s (0x%x)", semantic_name,
             esp_err_to_name(result), static_cast<unsigned>(result));
    if (result != ESP_OK) {
        ESP_LOGE(kTag,
                 "%s was not delivered; automatic retry is prohibited",
                 semantic_name);
    }
}

void PongWorker(void*) {
    uint8_t signal = 0;
    if (xQueueReceive(s_pong_queue, &signal, portMAX_DELAY) == pdTRUE) {
        const esp_err_t result = agent_link_push_event(
            AGENT_EVT_CUSTOM,
            reinterpret_cast<const uint8_t*>(kDevicePong),
            std::strlen(kDevicePong));
        LogSendResult(kDevicePong, result);
    }

    ESP_LOGI(kTag, "DEVICE_PONG worker finished; no further PONG sends allowed");
    vTaskDelete(nullptr);
}

void OnAppPing(const char* id, const uint8_t* args, size_t len, void*) {
    const bool endpoint_matches =
        id != nullptr && std::strcmp(id, kPingEndpointId) == 0;
    const bool payload_matches =
        args != nullptr && len == std::strlen(kAppPing) &&
        std::memcmp(args, kAppPing, len) == 0;

    ESP_LOGI(kTag,
             "Generic I/O callback: endpoint_match=%d payload_match=%d len=%u",
             endpoint_matches ? 1 : 0, payload_matches ? 1 : 0,
             static_cast<unsigned>(len));

    if (!endpoint_matches || !payload_matches) {
        ESP_LOGW(kTag, "APP_PING rejected; no DEVICE_PONG will be queued");
        return;
    }

    bool expected = false;
    if (!s_ping_queued.compare_exchange_strong(expected, true)) {
        ESP_LOGW(kTag, "duplicate APP_PING ignored; one-shot proof already queued");
        return;
    }

    const uint8_t signal = 1;
    if (xQueueSend(s_pong_queue, &signal, 0) != pdTRUE) {
        ESP_LOGE(kTag, "APP_PING observed but DEVICE_PONG queue send failed");
        return;
    }

    ESP_LOGI(kTag, "APP_PING observed; DEVICE_PONG queued outside callback");
}

void HelloWorker(void*) {
    ulTaskNotifyTake(pdTRUE, portMAX_DELAY);
    vTaskDelay(kHelloDelay);

    const uint16_t mtu = agent_transport_ble_att_mtu();
    ESP_LOGI(kTag,
             "pre-HELLO evidence: sdk_state=%s att_mtu=%u; acceptance still "
             "requires prior 0xFFC4 subscription and manifest logs",
             StateName(agent_link_state()), static_cast<unsigned>(mtu));

    const esp_err_t result = agent_link_push_event(
        AGENT_EVT_CUSTOM,
        reinterpret_cast<const uint8_t*>(kDeviceHello),
        std::strlen(kDeviceHello));
    LogSendResult(kDeviceHello, result);

    ESP_LOGI(kTag, "DEVICE_HELLO worker finished; no retry will be attempted");
    vTaskDelete(nullptr);
}

void StabilityMonitor(void*) {
    for (;;) {
        vTaskDelay(kStabilityLogPeriod);
        ESP_LOGI(kTag,
                 "stability: state=%s att_mtu=%u free_heap=%u min_free_heap=%u",
                 StateName(agent_link_state()),
                 static_cast<unsigned>(agent_transport_ble_att_mtu()),
                 static_cast<unsigned>(esp_get_free_heap_size()),
                 static_cast<unsigned>(esp_get_minimum_free_heap_size()));
    }
}

void OnAgentState(agent_state_t state, void*) {
    ESP_LOGI(kTag,
             "SDK state callback: %s (%d); this alone does not prove "
             "encryption, 0xFFC4 subscription, manifest, or App control",
             StateName(state), static_cast<int>(state));

    if (state == AGENT_STATE_READY && s_hello_task != nullptr) {
        xTaskNotifyGive(s_hello_task);
    }

    if (state == AGENT_STATE_DISCONNECTED) {
        ESP_LOGI(kTag,
                 "BLE disconnected; verify the SDK advertising-resume log "
                 "separately");
    }
}

bool StartTask(TaskFunction_t function, const char* name, uint32_t stack_size,
               void* argument, UBaseType_t priority, TaskHandle_t* handle) {
    const BaseType_t created =
        xTaskCreate(function, name, stack_size, argument, priority, handle);
    if (created != pdPASS) {
        ESP_LOGE(kTag, "failed to create task '%s'", name);
        return false;
    }
    return true;
}

}  // namespace

extern "C" void app_main(void) {
    ESP_LOGI(kTag,
             "TASK-005 minimal transport firmware; no LCD/Camera/Audio/SD/GPIO "
             "feature logic");

    s_pong_queue = xQueueCreate(1, sizeof(uint8_t));
    if (s_pong_queue == nullptr) {
        ESP_LOGE(kTag, "failed to create DEVICE_PONG queue");
        return;
    }

    if (!StartTask(HelloWorker, "t005_hello", 3072, nullptr, 5,
                   &s_hello_task) ||
        !StartTask(PongWorker, "t005_pong", 3072, nullptr, 5, nullptr) ||
        !StartTask(StabilityMonitor, "t005_stability", 3072, nullptr, 4,
                   nullptr)) {
        return;
    }

    agent_link_config_t config = {};
    config.device_name = kDeviceName;
    config.caps = 0;
    config.output = nullptr;
    config.on_state = OnAgentState;
    config.state_ctx = nullptr;
    config.transport = AGENT_TRANSPORT_BLE;
    config.wifi = nullptr;
    config.manufacturer = "Wonder Quest";
    config.model = "TASK-005 transport proof";
    config.firmware_rev = "task005-v1";

    esp_err_t result = agent_link_init(&config);
    ESP_LOGI(kTag, "agent_link_init: %s (0x%x), caps=0",
             esp_err_to_name(result), static_cast<unsigned>(result));
    if (result != ESP_OK) {
        return;
    }

    s_ping_endpoint.id = kPingEndpointId;
    s_ping_endpoint.dir = AGENT_IO_OUT;
    s_ping_endpoint.kind = kPingKind;
    s_ping_endpoint.value = AGENT_VAL_STR;
    s_ping_endpoint.unit = nullptr;
    s_ping_endpoint.desc = kPingDescription;
    s_ping_endpoint.range_min = 0.0F;
    s_ping_endpoint.range_max = 0.0F;
    s_ping_endpoint.rate_hz = 0;
    s_ping_endpoint.args_schema = nullptr;
    s_ping_endpoint.display_name = kPingDisplayName;
    s_ping_endpoint.audience = AGENT_AUD_USER;
    s_ping_endpoint.enum_json = nullptr;
    s_ping_endpoint.default_json = nullptr;
    s_ping_endpoint.event = AGENT_EVT_PERIODIC;

    result = agent_link_register_io(&s_ping_endpoint, OnAppPing, nullptr);
    ESP_LOGI(kTag, "agent_link_register_io('%s'): %s (0x%x)",
             kPingEndpointId, esp_err_to_name(result),
             static_cast<unsigned>(result));
    if (result != ESP_OK) {
        return;
    }

    result = agent_link_start();
    ESP_LOGI(kTag, "agent_link_start: %s (0x%x)", esp_err_to_name(result),
             static_cast<unsigned>(result));
    if (result != ESP_OK) {
        return;
    }

    ESP_LOGI(kTag,
             "agent_link started; waiting for official ROROLEE discovery and "
             "binding");
}
