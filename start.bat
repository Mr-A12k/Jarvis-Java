@echo off
title JARVIS AI Launcher
echo ========================================================
echo               Starting J.A.R.V.I.S. AI
echo ========================================================
echo.
cd /d "%~dp0"

echo Select Launch Mode:
echo   [1] Web Browser Mode (Opens JARVIS in default browser)
echo   [2] Desktop Studio App (Standalone Chromium App Window)
echo   [3] Both Web and Desktop App (Shared Backend)
echo   [4] Backend Console Server Only
echo.

choice /c 1234 /t 5 /d 1 /m "Choose an option (defaults to 1 in 5s):"

if errorlevel 4 goto BACKEND_ONLY
if errorlevel 3 goto BOTH_MODES
if errorlevel 2 goto DESKTOP_APP
if errorlevel 1 goto WEB_MODE

:WEB_MODE
echo [*] Launching Web Mode...
call "%~dp0start-web.bat"
goto END

:DESKTOP_APP
echo [*] Launching Desktop App Mode...
call "%~dp0start-coding-app.bat"
goto END

:BOTH_MODES
echo [*] Launching Both Web and Desktop App Mode...
start "" "%~dp0start-web.bat"
timeout /t 2 /nobreak >nul
call "%~dp0start-coding-app.bat"
goto END

:BACKEND_ONLY
echo [*] Launching Backend Console Server Only...
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\run.ps1"
goto END

:END
