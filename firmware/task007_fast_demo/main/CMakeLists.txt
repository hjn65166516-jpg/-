idf_component_register(SRCS "main.c" "protocol.c" "lcd_demo.c" "button.c"
                           "camera_demo.c"
                       INCLUDE_DIRS "."
                       REQUIRES esp_lcd driver json esp_system freertos
                                esp_common esp32-camera)
