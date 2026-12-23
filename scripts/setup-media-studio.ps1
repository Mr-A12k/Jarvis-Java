# =============================================================================
# Jarvis AI Personal Media Studio - Setup Script
# =============================================================================
# Uses the existing .venv-media (Python 3.11) and installs all dependencies
# for text-to-photo, image/text-to-video, voice cloning, and FFmpeg muxing.
# =============================================================================

$ErrorActionPreference = "Stop"

$VENV_DIR   = "d:\Jarvis\jarvis-ai\.venv-media"
$PYTHON_EXE = "$VENV_DIR\Scripts\python.exe"
$PIP_EXE    = "$VENV_DIR\Scripts\pip.exe"
$HF_HOME    = "C:\Users\Kabil\.cache\jarvis_studio"

# ---------------------------------------------------------------------------
# 1. Verify the venv exists
# ---------------------------------------------------------------------------
if (-Not (Test-Path $PYTHON_EXE)) {
    Write-Host "[ERROR] Python venv not found at $PYTHON_EXE" -ForegroundColor Red
    Write-Host "        Create it first:  python -m venv `"$VENV_DIR`""
    exit 1
}
Write-Host "[OK] Found Python venv at $VENV_DIR" -ForegroundColor Green

# ---------------------------------------------------------------------------
# 2. Set HF_HOME so all model weights land on the SSD cache
# ---------------------------------------------------------------------------
$env:HF_HOME = $HF_HOME
[System.Environment]::SetEnvironmentVariable("HF_HOME", $HF_HOME, "User")
Write-Host "[OK] HF_HOME set to $HF_HOME" -ForegroundColor Green

# Create cache directory if it doesn't exist
if (-Not (Test-Path $HF_HOME)) {
    New-Item -ItemType Directory -Path $HF_HOME -Force | Out-Null
    Write-Host "[OK] Created cache directory $HF_HOME" -ForegroundColor Green
}

# ---------------------------------------------------------------------------
# 3. Upgrade pip
# ---------------------------------------------------------------------------
Write-Host "`n[STEP] Upgrading pip..." -ForegroundColor Cyan
& $PYTHON_EXE -m pip install --upgrade pip

# ---------------------------------------------------------------------------
# 4. Install PyTorch with CUDA 12.4
# ---------------------------------------------------------------------------
Write-Host "`n[STEP] Installing PyTorch (CUDA 12.4)..." -ForegroundColor Cyan
& $PIP_EXE install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu124

# ---------------------------------------------------------------------------
# 5. Install diffusers, transformers, and all media-studio dependencies
# ---------------------------------------------------------------------------
Write-Host "`n[STEP] Installing media-studio Python packages..." -ForegroundColor Cyan
& $PIP_EXE install `
    "diffusers>=0.30.0" `
    transformers `
    accelerate `
    safetensors `
    imageio `
    "imageio[ffmpeg]" `
    f5-tts `
    soundfile `
    scipy `
    pillow `
    fastapi `
    uvicorn `
    python-multipart

# ---------------------------------------------------------------------------
# 6. Create output directories
# ---------------------------------------------------------------------------
$outputDirs = @(
    "d:\Jarvis\jarvis-ai\data\media\photos",
    "d:\Jarvis\jarvis-ai\data\media\videos",
    "d:\Jarvis\jarvis-ai\data\media\voices"
)
foreach ($dir in $outputDirs) {
    if (-Not (Test-Path $dir)) {
        New-Item -ItemType Directory -Path $dir -Force | Out-Null
    }
}
Write-Host "[OK] Output directories ready" -ForegroundColor Green

# ---------------------------------------------------------------------------
# 7. Check for FFmpeg
# ---------------------------------------------------------------------------
Write-Host ""
$ffmpegPath = Get-Command ffmpeg -ErrorAction SilentlyContinue
if ($ffmpegPath) {
    Write-Host "[OK] ffmpeg found at $($ffmpegPath.Source)" -ForegroundColor Green
} else {
    Write-Host "[WARNING] ffmpeg not found on PATH!" -ForegroundColor Yellow
    Write-Host "  The /api/media/compose endpoint requires ffmpeg."
    Write-Host "  Install options:"
    Write-Host "    1. winget install Gyan.FFmpeg"
    Write-Host "    2. choco install ffmpeg"
    Write-Host "    3. Download from https://ffmpeg.org/download.html and add to PATH"
}

# ---------------------------------------------------------------------------
# Done
# ---------------------------------------------------------------------------
Write-Host "`n========================================" -ForegroundColor Green
Write-Host " Jarvis Media Studio setup complete!" -ForegroundColor Green
Write-Host " Start the server:  .\scripts\start-media-studio.ps1" -ForegroundColor Green
Write-Host "========================================`n" -ForegroundColor Green
