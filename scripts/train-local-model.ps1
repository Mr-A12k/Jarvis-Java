<#
.SYNOPSIS
    JARVIS Autonomous Training & Local Model Fine-Tuning Pipeline (QLoRA & Ollama).

.DESCRIPTION
    Autonomous fine-tuning and deployment orchestration script supporting:
    - Mode QLoRA : Local 4-bit QLoRA fine-tuning using Unsloth/Transformers strictly capped
                   for NVIDIA GeForce RTX 2050 (4GB VRAM: batch_size=1, grad_accum=4, seq_len=1024).
    - Mode Ollama: Continuous factual grounding and Modelfile updates for Ollama models (jarvis-researcher:latest).
    - OpenJarvis : Trace logging and ground-truth benchmark evaluation against synthetic_knowledge_dataset.jsonl.

.PARAMETER Mode
    Training architecture mode: "QLoRA", "Ollama", or "All" (Default: "QLoRA").

.PARAMETER ModelName
    Base model identifier on Hugging Face (e.g. Qwen/Qwen2.5-1.5B-Instruct, Qwen/Qwen2.5-3B-Instruct)
    or Ollama model tag.

.PARAMETER DatasetPath
    Custom path to JSONL training dataset. Defaults to data/training/synthetic_knowledge_dataset.jsonl.

.PARAMETER Epochs
    Number of training epochs (Default: 3).

.PARAMETER MaxSeqLength
    Maximum sequence length in tokens (Default: 1024, capped for 4GB VRAM).

.PARAMETER BatchSize
    Per-device training batch size (Default: 1, strict guardrail for RTX 2050 4GB).

.PARAMETER GradientAccumulationSteps
    Gradient accumulation steps (Default: 4, effective batch size = 4).

.PARAMETER ExportMerged
    Merge trained LoRA adapter weights into full 16-bit standalone checkpoint.

.PARAMETER ExportGGUF
    Export checkpoint to GGUF format and generate Ollama Modelfile.

.PARAMETER DryRun
    Perform offline validation of dataset syntax, token lengths, and 4GB VRAM budget.

.PARAMETER CheckEnv
    Display environment and GPU diagnostics.

.PARAMETER Evaluate
    Run OpenJarvis ground-truth benchmark evaluation against live models.

.PARAMETER StatusOnly
    Display model status, training datasets, and OpenJarvis trace metrics.

.PARAMETER Force
    Bypass interactive confirmations.
#>

[CmdletBinding()]
param (
    [Parameter(Position=0)]
    [ValidateSet("QLoRA", "Ollama", "All")]
    [string]$Mode = "QLoRA",

    [string]$ModelName = "Qwen/Qwen2.5-1.5B-Instruct",
    [string]$DatasetPath = "",
    [int]$Epochs = 3,
    [int]$MaxSeqLength = 1024,
    [int]$BatchSize = 1,
    [int]$GradientAccumulationSteps = 4,
    [switch]$ExportMerged,
    [switch]$ExportGGUF,
    [switch]$DryRun,
    [switch]$CheckEnv,
    [switch]$Evaluate,
    [switch]$StatusOnly,
    [switch]$Force,
    [string]$PythonExe = ""
)

$ErrorActionPreference = "Stop"
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Definition
$Workspace = Split-Path -Parent $ScriptDir

# Locate the most appropriate Python interpreter (prefer dedicated GPU training environment)
if (-not $PythonExe) {
    if (Test-Path "$Workspace\.venv-train\Scripts\python.exe") {
        $PythonExe = "$Workspace\.venv-train\Scripts\python.exe"
    } elseif (Test-Path "$Workspace\.venv\Scripts\python.exe") {
        $PythonExe = "$Workspace\.venv\Scripts\python.exe"
    } else {
        $cmd = Get-Command python -ErrorAction SilentlyContinue
        if ($cmd) {
            $PythonExe = $cmd.Source
        } else {
            $PythonExe = "python"
        }
    }
}

Write-Host "==========================================================" -ForegroundColor Cyan
Write-Host "   JARVIS Autonomous Model Training & QLoRA Pipeline      " -ForegroundColor Cyan
Write-Host "==========================================================" -ForegroundColor Cyan
Write-Host "• Active Mode       : $Mode" -ForegroundColor White
Write-Host "• Python Executable : $PythonExe" -ForegroundColor DarkGray
Write-Host "• Target Hardware   : NVIDIA GeForce RTX 2050 (4GB VRAM Cap)" -ForegroundColor DarkGray
Write-Host "----------------------------------------------------------" -ForegroundColor Cyan

# 1. Status Check
if ($StatusOnly) {
    Write-Host "[*] Fetching Ollama Realtime Research Model Status..." -ForegroundColor Yellow
    & $PythonExe "$ScriptDir\train_facts_model.py" --status

    Write-Host "`n[*] Fetching OpenJarvis Agent Trace Metrics..." -ForegroundColor Yellow
    & $PythonExe "$ScriptDir\openjarvis_trace_logger.py" --stats

    Write-Host "`n[*] Inspecting QLoRA Checkpoint Outputs..." -ForegroundColor Yellow
    $qloraOut = "$Workspace\data\training\qlora_output"
    if (Test-Path $qloraOut) {
        $items = Get-ChildItem -Path $qloraOut
        Write-Host "  Found $(@($items).Count) items in $qloraOut" -ForegroundColor Green
        foreach ($item in $items) {
            Write-Host "  - $($item.Name)" -ForegroundColor DarkCyan
        }
    } else {
        Write-Host "  No previous QLoRA outputs located at $qloraOut." -ForegroundColor DarkGray
    }
    exit 0
}

# 2. OpenJarvis Benchmark Evaluation
if ($Evaluate) {
    Write-Host "[*] Executing OpenJarvis Ground-Truth Benchmark Evaluation (Top 10 Benchmark Slices)..." -ForegroundColor Yellow
    & $PythonExe "$ScriptDir\openjarvis_trace_logger.py" --evaluate --benchmark "$Workspace\data\training\synthetic_knowledge_dataset.jsonl" --max_samples 10
    exit $LASTEXITCODE
}

# 3. Environment Check
if ($CheckEnv) {
    & $PythonExe "$ScriptDir\train_qlora_unsloth.py" --check_env
    exit $LASTEXITCODE
}

# 4. Mode Execution
if ($Mode -eq "Ollama" -or $Mode -eq "All") {
    Write-Host "[*] [Mode: Ollama] Compiling live facts and updating Ollama model..." -ForegroundColor Yellow
    & $PythonExe "$ScriptDir\train_facts_model.py"
    if ($LASTEXITCODE -ne 0) {
        Write-Host "[!] Ollama model compilation encountered an issue." -ForegroundColor Red
        if ($Mode -ne "All") { exit $LASTEXITCODE }
    } else {
        Write-Host "[+] Ollama model updated successfully!" -ForegroundColor Green
    }
}

if ($Mode -eq "QLoRA" -or $Mode -eq "All") {
    Write-Host "[*] [Mode: QLoRA] Launching local fine-tuning pipeline..." -ForegroundColor Yellow
    
    $argsList = @(
        "$ScriptDir\train_qlora_unsloth.py",
        "--model_name", $ModelName,
        "--max_seq_length", $MaxSeqLength,
        "--batch_size", $BatchSize,
        "--gradient_accumulation_steps", $GradientAccumulationSteps,
        "--epochs", $Epochs
    )

    if ($DatasetPath) {
        $argsList += @("--dataset_path", $DatasetPath)
    }
    if ($DryRun) {
        $argsList += "--dry_run"
    }
    if ($ExportMerged) {
        $argsList += "--export_merged"
    }
    if ($ExportGGUF) {
        $argsList += "--export_gguf"
    }

    & $PythonExe $argsList

    if ($LASTEXITCODE -eq 0) {
        Write-Host "`n[+] QLoRA pipeline completed successfully!" -ForegroundColor Green
        Write-Host "    LoRA adapters and Modelfile available in data/training/qlora_output" -ForegroundColor Green
    } else {
        Write-Host "`n[!] QLoRA pipeline encountered an issue. See logs above." -ForegroundColor Red
        exit $LASTEXITCODE
    }
}
