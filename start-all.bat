@echo off
title JARVIS AI - Complete System (Backend + Media Studio + Web UI)
echo ========================================================
echo        JARVIS AI - Launching Full System
echo   Backend (18080) + Media Studio GPU Engine (18089)
echo ========================================================
echo.
cd /d "%~dp0"

powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\start-all.ps1"
if %ERRORLEVEL% neq 0 (
    echo.
    echo [!] Launcher exited with error code %ERRORLEVEL%.
    pause
)
