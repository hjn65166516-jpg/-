cmake_minimum_required(VERSION 3.16)

# Minimal build-proof harness for the world_growth component.
# NOT integrated into firmware/task007_fast_demo.
# Used only to verify compilation against ESP-IDF 5.5.4 / esp32s3.
#
# From test_build/, "../.." resolves to ui/ which contains world_growth/.
# This matches the path used from firmware/task007_fast_demo ("../../ui").
set(EXTRA_COMPONENT_DIRS "${CMAKE_CURRENT_SOURCE_DIR}/../..")

include($ENV{IDF_PATH}/tools/cmake/project.cmake)
project(wq_world_ui_build_test)
