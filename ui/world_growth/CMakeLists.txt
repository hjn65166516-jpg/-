cmake_minimum_required(VERSION 3.16)

# Wonder Quest — World Growth UI component.
# This is a standalone ESP-IDF component.
# Add it to the caller's CMakeLists.txt via:
#   set(EXTRA_COMPONENT_DIRS "<repo-root>/ui/world_growth")
# then list "world_ui" in the caller's REQUIRES.

idf_component_register(
    SRCS       "src/world_ui.c"
    INCLUDE_DIRS "include"
    REQUIRES   esp_lcd freertos
)
