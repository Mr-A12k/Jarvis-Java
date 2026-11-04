@echo off
title JARVIS Coding Agent - Desktop Studio
echo ========================================================
echo        JARVIS AI Coding Agent - Desktop Studio
echo        Autonomous Long-Running Development Agent
echo ========================================================
echo.
cd /d "%~dp0"

set EXTRA_ARGS=%*
if "%EXTRA_ARGS%"=="" set EXTRA_ARGS=-Port 18080

powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\start-desktop-app.ps1" -View coding %EXTRA_ARGS%
if %ERRORLEVEL% neq 0 (
    echo.
    echo [!] Desktop Studio launcher exited with error code %ERRORLEVEL%.
    pause
) else (
    timeout /t 3 /nobreak >nul
)
