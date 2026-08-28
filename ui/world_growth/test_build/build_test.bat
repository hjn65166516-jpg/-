@echo off
set MSYSTEM=
set PYTHONUTF8=1
call D:\esp-idf\export.bat > D:\黑客松\ui\world_growth\test_build\build_log.txt 2>&1
if errorlevel 1 (
    echo EXPORT_FAILED >> D:\黑客松\ui\world_growth\test_build\build_log.txt
    exit /b 1
)
echo === set-target === >> D:\黑客松\ui\world_growth\test_build\build_log.txt 2>&1
cd /d D:\黑客松\ui\world_growth\test_build
idf.py set-target esp32s3 >> D:\黑客松\ui\world_growth\test_build\build_log.txt 2>&1
if errorlevel 1 (
    echo SET_TARGET_FAILED >> D:\黑客松\ui\world_growth\test_build\build_log.txt
    exit /b 1
)
echo === build === >> D:\黑客松\ui\world_growth\test_build\build_log.txt
idf.py build >> D:\黑客松\ui\world_growth\test_build\build_log.txt 2>&1
if errorlevel 1 (
    echo BUILD_FAILED >> D:\黑客松\ui\world_growth\test_build\build_log.txt
    exit /b 1
)
echo BUILD_OK >> D:\黑客松\ui\world_growth\test_build\build_log.txt
