param(
    [ValidateSet("assistant", "coding", "graph", "sessions", "settings", "media_studio")]
    [string]$View = "assistant",
    [int]$Port = 18080,
    [switch]$ForceRestart
)

$ErrorActionPreference = 'Stop'
$JarvisRoot = Split-Path $PSScriptRoot -Parent
$TargetUrl = "http://127.0.0.1:$Port/#$View"

Write-Host "========================================================" -ForegroundColor Cyan
Write-Host "       JARVIS AI - Web Launcher (Port: $Port, View: $View)" -ForegroundColor Cyan
Write-Host "========================================================" -ForegroundColor Cyan

# 1. Health check backend on port $Port
$backendReady = $false
try {
    $conn = New-Object System.Net.Sockets.TcpClient("127.0.0.1", $Port)
    $conn.Close()
    $backendReady = $true
} catch {
    $backendReady = $false
}

if (-not $backendReady -or $ForceRestart) {
    Write-Host "[*] Launching JARVIS backend on port $Port in background..." -ForegroundColor Yellow
    Start-Process powershell -ArgumentList "-NoProfile -ExecutionPolicy Bypass -File `"$PSScriptRoot/run.ps1`" -Port $Port" -WindowStyle Minimized
    
    Write-Host "[*] Waiting for backend to bind port $Port..." -ForegroundColor Yellow
    $retries = 30
    while ($retries -gt 0) {
        Start-Sleep -Seconds 1
        try {
            $conn = New-Object System.Net.Sockets.TcpClient("127.0.0.1", $Port)
            $conn.Close()
            $backendReady = $true
            break
        } catch {
            $retries--
        }
    }
    
    if (-not $backendReady) {
        Write-Warning "Backend did not respond in time on port $Port. Opening browser anyway..."
    } else {
        Write-Host "[+] JARVIS Backend online on port $Port!" -ForegroundColor Green
    }
} else {
    Write-Host "[+] JARVIS Backend is already active on port $Port (Reusing shared instance)." -ForegroundColor Green
}

# 2. Open in default browser
Write-Host "[+] Launching Web UI at $TargetUrl..." -ForegroundColor Green
Start-Process $TargetUrl

Write-Host "========================================================" -ForegroundColor Cyan
Write-Host " Web UI is opened. Both Web and Desktop App can run" -ForegroundColor Cyan
Write-Host " simultaneously sharing backend port $Port." -ForegroundColor Cyan
Write-Host "========================================================" -ForegroundColor Cyan
