@echo off
title JARVIS - Local Ollama Service
echo ========================================================
echo           Starting Local Ollama Runtime
echo ========================================================
echo.
cd /d "%~dp0"
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\start-ollama.ps1"
pause
