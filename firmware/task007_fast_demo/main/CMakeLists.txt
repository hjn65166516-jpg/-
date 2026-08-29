idf_component_register(SRCS "main.c" "protocol.c" "jsonl_writer.c"
                           "lcd_demo.c" "button.c"
                           "camera_demo.c" "camera_preview.c"
                           "rgb565_pipeline.c"
                           "green_verifier.c" "camera_color_diag.c"
                           "demo_fsm.c" "chinese_glyphs.c"
                       INCLUDE_DIRS "."
                       REQUIRES esp_lcd driver json esp_system freertos
                                esp_common esp_timer esp32-camera)
