@echo off
title JARVIS Media Studio AI Engine (Port 18089)
echo ========================================================
echo        JARVIS Media Studio - AI GPU Engine
echo   Photo Generation - Image-to-Video - Voice Cloning
echo   Hardware Target: NVIDIA GeForce RTX 2050 (CUDA)
echo ========================================================
echo.
cd /d "%~dp0"

powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\start-media-studio.ps1"
if %ERRORLEVEL% neq 0 (
    echo.
    echo [!] Media Studio engine exited with error code %ERRORLEVEL%.
    pause
)
