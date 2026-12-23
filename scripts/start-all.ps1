# =============================================================================
# Jarvis AI - Master System Launcher (All Services)
# Launches Backend (Port 18080) + Media Studio GPU Engine (Port 18089) + Web UI
# =============================================================================

$ErrorActionPreference = "Stop"
$JarvisRoot = Split-Path $PSScriptRoot -Parent

Write-Host "========================================================" -ForegroundColor Cyan
Write-Host "         JARVIS AI - Complete System Launcher" -ForegroundColor Cyan
Write-Host "  Backend (18080) + Media Studio (18089) + Web UI" -ForegroundColor Cyan
Write-Host "========================================================" -ForegroundColor Cyan

# 1. Check & start Media Studio Engine on port 18089
$mediaReady = $false
try {
    $conn = New-Object System.Net.Sockets.TcpClient("127.0.0.1", 18089)
    $conn.Close()
    $mediaReady = $true
} catch {
    $mediaReady = $false
}

if (-not $mediaReady) {
    Write-Host "[*] Launching Media Studio GPU Engine (Port 18089) in background..." -ForegroundColor Yellow
    Start-Process powershell -ArgumentList "-NoProfile -ExecutionPolicy Bypass -File `"$PSScriptRoot\start-media-studio.ps1`"" -WindowStyle Minimized
    Write-Host "[+] Media Studio process spawned." -ForegroundColor Green
} else {
    Write-Host "[+] Media Studio Engine is already active on port 18089." -ForegroundColor Green
}

# 2. Check & start Backend and open Web UI
Write-Host "[*] Launching JARVIS Backend & Web UI..." -ForegroundColor Yellow
& "$PSScriptRoot\start-web.ps1"
