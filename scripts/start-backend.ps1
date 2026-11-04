param(
    [int]$HeapMb = 512,
    [int]$Port = 18080,
    [switch]$Restart,
    [switch]$NoKill
)
$ErrorActionPreference = 'Stop'
$JarvisRoot = Split-Path $PSScriptRoot -Parent
. "$PSScriptRoot/java.ps1"
. "$PSScriptRoot/load-env.ps1"
if ($env:JARVIS_AUTH_MODE -eq 'token' -and -not $env:JARVIS_API_TOKEN) { throw 'Token mode requires JARVIS_API_TOKEN in .env.' }
if ($HeapMb -lt 128 -or $HeapMb -gt 2048) { throw 'HeapMb must be between 128 and 2048.' }
$JarvisJar = Join-Path $JarvisRoot 'backend/target/jarvis-backend-0.1.0-SNAPSHOT.jar'
if (-not (Test-Path -LiteralPath $JarvisJar)) { throw 'Run ./scripts/build.ps1 first.' }

# Check if requested port is already listening
$conflicts = Get-NetTCPConnection -LocalPort $Port -ErrorAction SilentlyContinue
if ($conflicts) {
    if (-not $Restart -or $NoKill) {
        Write-Host "[+] JARVIS backend is already running on port $Port." -ForegroundColor Green
        exit 0
    }
    $pids = $conflicts | Select-Object -ExpandProperty OwningProcess -Unique | Where-Object { $_ -gt 0 }
    foreach ($p in $pids) {
        Write-Host "Restart requested: Releasing port $Port by stopping process PID $p..." -ForegroundColor Yellow
        Stop-Process -Id $p -Force -ErrorAction SilentlyContinue
    }
    Start-Sleep -Milliseconds 600
}

# Ensure Ollama is running
$ollamaListening = Get-NetTCPConnection -LocalPort 11434 -State Listen -ErrorAction SilentlyContinue
if (-not $ollamaListening) {
    Write-Host "Notice: Ollama is offline. Starting local Ollama service in background..." -ForegroundColor Cyan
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

$env:JARVIS_PORT = $Port
Write-Host "Starting JARVIS backend process on port $Port..." -ForegroundColor Green
& $JarvisJava '-Xms64m' "-Xmx${HeapMb}m" '-XX:MaxDirectMemorySize=128m' -jar $JarvisJar
if ($LASTEXITCODE -ne 0) { throw "Backend stopped with error on port $Port." }
  
