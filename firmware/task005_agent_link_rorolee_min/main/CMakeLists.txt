idf_component_register(
    SRCS "app_main.cpp"
    INCLUDE_DIRS "."
    REQUIRES agent_link freertos esp_system
)

target_compile_options(${COMPONENT_LIB} PRIVATE -Wall -Wextra -Werror)
