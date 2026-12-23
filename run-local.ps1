param([switch]$Install)
$ErrorActionPreference = 'Stop'
$projectRoot = $PSScriptRoot
. (Join-Path $projectRoot 'scripts/load-env.ps1')
$localWhisper = Join-Path $projectRoot '.tools/whisper-b5907/Release/whisper-cli.exe'
if (-not $env:JARVIS_WHISPER_CPP -and (Test-Path -LiteralPath $localWhisper -PathType Leaf)) {
    $env:JARVIS_WHISPER_CPP = $localWhisper
}
foreach ($size in 'small', 'tiny') {
    $modelFile = Join-Path $projectRoot ".tools/ggml-$size-q5_1.bin"
    if (-not $env:JARVIS_WHISPER_MODEL -and (Test-Path -LiteralPath $modelFile -PathType Leaf)) {
        $env:JARVIS_WHISPER_MODEL = $modelFile
    }
}
foreach ($commandName in @('mvn.cmd', 'npm.cmd')) {
    if (-not (Get-Command $commandName -ErrorAction SilentlyContinue)) { throw "Missing $commandName. Install JDK 21, Maven, and Node.js." }
}
$javaExe = if ($env:JAVA_HOME) { Join-Path $env:JAVA_HOME 'bin/java.exe' } else { $null }
if (-not $javaExe -or -not (Test-Path -LiteralPath $javaExe)) {
    $javaCommand = Get-Command java.exe -ErrorAction SilentlyContinue
    if ($javaCommand) { $javaExe = $javaCommand.Source }
}
if (-not $javaExe) { throw 'Missing java.exe. Install JDK 21.' }
$previousErrorAction = $ErrorActionPreference
$ErrorActionPreference = 'Continue'
$javaVersion = (& $javaExe -version 2>&1 | Out-String)
$ErrorActionPreference = $previousErrorAction
if ($javaVersion -notmatch 'version "21\.') { throw 'JARVIS requires JDK 21.' }
if ($Install -or -not (Test-Path -LiteralPath (Join-Path $projectRoot 'frontend/node_modules'))) {
    Push-Location (Join-Path $projectRoot 'frontend')
    try { & npm.cmd ci; if ($LASTEXITCODE -ne 0) { throw 'npm ci failed.' } } finally { Pop-Location }
}
Push-Location (Join-Path $projectRoot 'backend')
try { & mvn.cmd -B -ntp package '-DskipTests'; if ($LASTEXITCODE -ne 0) { throw 'Backend package failed.' } }
finally { Pop-Location }
$backendJar = Join-Path $projectRoot 'backend/target/jarvis-backend-0.1.0-SNAPSHOT.jar'
if (-not (Test-Path -LiteralPath $backendJar)) { throw 'Backend JAR was not created.' }
$port = if ($env:JARVIS_PORT) { [int]$env:JARVIS_PORT } else { 18080 }
if ($port -ne 18080) { throw 'The local Vite proxy requires JARVIS_PORT=18080.' }
try { $listener = [System.Net.Sockets.TcpClient]::new('127.0.0.1', $port); $listener.Dispose(); throw "Port $port is already in use." }
catch [System.Net.Sockets.SocketException] { }
$backend = Start-Process -FilePath $javaExe -ArgumentList @('-jar', "`"$backendJar`"") -WorkingDirectory $projectRoot -PassThru -WindowStyle Hidden -RedirectStandardOutput (Join-Path $projectRoot 'backend-local.log') -RedirectStandardError (Join-Path $projectRoot 'backend-local-error.log')
try {
    $healthUrl = "http://127.0.0.1:$port/api/v1/health/live"
    $ready = $false
    for ($attempt = 0; $attempt -lt 60; $attempt++) {
        if ($backend.HasExited) { throw "Backend exited during startup. See backend-local-error.log." }
        try { Invoke-RestMethod -Uri $healthUrl -TimeoutSec 2 | Out-Null; $ready = $true; break } catch { Start-Sleep -Seconds 1 }
    }
    if (-not $ready) { throw "Backend did not become healthy at $healthUrl. See backend-local-error.log." }
    Write-Host "Backend: http://127.0.0.1:$port (backend-local.log)" -ForegroundColor Cyan
    Write-Host 'UI: http://127.0.0.1:5173 — press Ctrl+C to stop both.' -ForegroundColor Cyan
    Push-Location (Join-Path $projectRoot 'frontend')
    try { & npm.cmd run dev -- --host 127.0.0.1; if ($LASTEXITCODE -ne 0) { throw 'UI failed.' } }
    finally { Pop-Location }
} finally { if ($backend -and -not $backend.HasExited) { Stop-Process -Id $backend.Id -Force -ErrorAction SilentlyContinue; $backend.WaitForExit() } }
