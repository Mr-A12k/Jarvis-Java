@echo off
title JARVIS AI Launcher
echo ========================================================
echo               Starting J.A.R.V.I.S. AI
echo ========================================================
echo.
cd /d "%~dp0"

echo Select Launch Mode:
echo   [1] Full System: Web UI + Media Studio Engine (Recommended)
echo   [2] Web Browser Mode (Backend + Web UI on Port 18080)
echo   [3] Desktop Studio App (Standalone Chromium Window)
echo   [4] Media Studio AI Engine Only (Photo/Video/Voice on Port 18089)
echo   [5] Backend Console Server Only
echo   [6] All Components (Web + Desktop App + Media Studio Engine)
echo.

choice /c 123456 /t 5 /d 1 /m "Choose an option (defaults to 1 in 5s):"

if errorlevel 6 goto ALL_COMPONENTS
if errorlevel 5 goto BACKEND_ONLY
if errorlevel 4 goto MEDIA_STUDIO_ONLY
if errorlevel 3 goto DESKTOP_APP
if errorlevel 2 goto WEB_MODE
if errorlevel 1 goto FULL_SYSTEM

:FULL_SYSTEM
echo [*] Launching Complete System (Web + Media Studio)...
call "%~dp0start-all.bat"
goto END

:WEB_MODE
echo [*] Launching Web Mode...
call "%~dp0start-web.bat"
goto END

:DESKTOP_APP
echo [*] Launching Desktop App Mode...
call "%~dp0start-coding-app.bat"
goto END

:MEDIA_STUDIO_ONLY
echo [*] Launching Media Studio AI Engine...
call "%~dp0start-media-studio.bat"
goto END

:BACKEND_ONLY
echo [*] Launching Backend Console Server Only...
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\run.ps1"
goto END

:ALL_COMPONENTS
echo [*] Launching All Components (Full System + Desktop App)...
start "" "%~dp0start-media-studio.bat"
timeout /t 2 /nobreak >nul
start "" "%~dp0start-web.bat"
timeout /t 2 /nobreak >nul
call "%~dp0start-coding-app.bat"
goto END

:END
