@echo off
set MSYSTEM=
set PYTHONUTF8=1
call D:\esp-idf\export.bat
if errorlevel 1 exit /b 1
cd /d D:\wq_task007_src
if errorlevel 1 exit /b 1
idf.py %*
