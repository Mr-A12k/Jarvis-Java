param(
    [switch]$Build,
    [int]$HeapMb = 512,
    [int]$Port = 18080,
    [switch]$Restart
)
$ErrorActionPreference = 'Stop'
$JarvisRoot = Split-Path $PSScriptRoot -Parent
. "$PSScriptRoot/java.ps1"

# 1. Check if backend is already listening on the requested port
$running = Get-NetTCPConnection -LocalPort $Port -ErrorAction SilentlyContinue
if ($running) {
    if (-not $Build -and -not $Restart) {
        Write-Host "[+] JARVIS backend is already running on port $Port." -ForegroundColor Green
        exit 0
    }
    $pids = $running | Select-Object -ExpandProperty OwningProcess -Unique | Where-Object { $_ -gt 0 }
    foreach ($p in $pids) {
        Write-Host "Stopping existing backend process on port $Port (PID: $p)..." -ForegroundColor Yellow
        Stop-Process -Id $p -Force -ErrorAction SilentlyContinue
    }
    Start-Sleep -Milliseconds 600
}

# 2. Rebuild if requested or if jar doesn't exist
$jar = Join-Path $JarvisRoot 'backend/target/jarvis-backend-0.1.0-SNAPSHOT.jar'
if ($Build -or (-not (Test-Path -LiteralPath $jar))) {
    Write-Host "Packaging latest JAR..." -ForegroundColor Cyan
    Push-Location (Join-Path $JarvisRoot 'backend')
    try {
        & mvn.cmd -B -ntp "-Dmaven.repo.local=$JarvisRoot/.tools/m2" package -DskipTests
        if ($LASTEXITCODE -ne 0) { throw 'Maven package failed.' }
    } finally {
        Pop-Location
    }
}

# 3. Check Ollama
$ollamaListening = Get-NetTCPConnection -LocalPort 11434 -State Listen -ErrorAction SilentlyContinue
if (-not $ollamaListening) {
    Write-Host "Starting Local Ollama Service on http://127.0.0.1:11434 in background..." -ForegroundColor Cyan
    Start-Process powershell -ArgumentList "-NoProfile -ExecutionPolicy Bypass -File `"$PSScriptRoot/start-ollama.ps1`"" -WindowStyle Minimized
    $retries = 8
    while ($retries -gt 0) {
        Start-Sleep -Seconds 1
        if (Get-NetTCPConnection -LocalPort 11434 -State Listen -ErrorAction SilentlyContinue) {
            Write-Host "[+] Local Ollama runtime online!" -ForegroundColor Green
            break
        }
        $retries--
    }
}

# 3b. Check Local Voice Clone Engine (port 18088)
$voiceCloneListening = Get-NetTCPConnection -LocalPort 18088 -State Listen -ErrorAction SilentlyContinue
if (-not $voiceCloneListening) {
    Write-Host "Starting Local Voice Clone Engine on http://127.0.0.1:18088 ..." -ForegroundColor Cyan
    Start-Process powershell -ArgumentList "-NoProfile -ExecutionPolicy Bypass -File `"$PSScriptRoot/start-voice-clone.ps1`"" -WindowStyle Hidden
}

# 3c. Check Background System Tray Wake-Word Listener
$trayRunning = Get-CimInstance Win32_Process -Filter "CommandLine LIKE '%tray_wakeword.py%'" -ErrorAction SilentlyContinue
if (-not $trayRunning) {
    Write-Host "Starting Background System Tray Wake-Word Listener ('Hey Jarvis')..." -ForegroundColor Cyan
    Start-Process powershell -ArgumentList "-NoProfile -ExecutionPolicy Bypass -File `"$PSScriptRoot/start-tray.ps1`"" -WindowStyle Hidden
}

# 4. Launch backend
Write-Host "Starting JARVIS Assistant on http://127.0.0.1:$Port ..." -ForegroundColor Green
& powershell -File "$PSScriptRoot/start-backend.ps1" -HeapMb $HeapMb -Port $Port
