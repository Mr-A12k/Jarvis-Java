@echo off
title JARVIS AI - Web Mode
echo ========================================================
echo           Starting JARVIS AI (Web Mode)
echo ========================================================
echo.
cd /d "%~dp0"

set EXTRA_ARGS=%*
if "%EXTRA_ARGS%"=="" set EXTRA_ARGS=-Port 18080

powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\start-web.ps1" %EXTRA_ARGS%
if %ERRORLEVEL% neq 0 (
    echo.
    echo [!] Web launcher exited with error code %ERRORLEVEL%.
    pause
) else (
    timeout /t 3 /nobreak >nul
)
