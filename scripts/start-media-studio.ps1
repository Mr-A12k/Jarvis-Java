# =============================================================================
# Jarvis AI Personal Media Studio - Start Server
# =============================================================================

$ErrorActionPreference = "Stop"

$VENV_DIR   = "d:\Jarvis\jarvis-ai\.venv-media"
$PYTHON_EXE = "$VENV_DIR\Scripts\python.exe"
$ACTIVATE   = "$VENV_DIR\Scripts\Activate.ps1"

# Set HF_HOME for model cache
$env:HF_HOME = "C:\Users\Kabil\.cache\jarvis_studio"

# Activate the virtual environment
if (Test-Path $ACTIVATE) {
    & $ACTIVATE
    Write-Host "[OK] Virtual environment activated" -ForegroundColor Green
} else {
    Write-Host "[ERROR] Cannot find venv activation script at $ACTIVATE" -ForegroundColor Red
    exit 1
}

Write-Host "[INFO] Starting Jarvis Media Studio server on port 18089..." -ForegroundColor Cyan
Write-Host "[INFO] HF_HOME = $env:HF_HOME" -ForegroundColor Cyan

# Launch the FastAPI server
& $PYTHON_EXE scripts/media_studio_server.py
