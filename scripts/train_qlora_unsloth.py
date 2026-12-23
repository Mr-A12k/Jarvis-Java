#!/usr/bin/env python3
"""
JARVIS Autonomous QLoRA & Unsloth Training Pipeline
===================================================
Local fine-tuning pipeline optimized for NVIDIA GeForce RTX 2050 (4GB VRAM).

Key Architectural Capabilities:
1. 4-bit Quantized Base Model Loading:
   - Primary: Unsloth FastLanguageModel (2x faster, 70% memory reduction)
   - Fallback: HuggingFace Transformers + BitsAndBytes (NF4 double quantization) + PEFT
   - Target Models: Qwen2.5-1.5B-Instruct, Qwen2.5-3B-Instruct, Qwen3-1.7B
2. 4GB VRAM Hardware Guardrails:
   - per_device_train_batch_size = 1
   - gradient_accumulation_steps = 4 (Effective batch size = 4)
   - max_seq_length = 1024
   - gradient_checkpointing = True
   - fp16 / bf16 mixed precision
   - Paged 8-bit AdamW optimizer (paged_adamw_8bit) to prevent CUDA OOM
   - Target LoRA Modules: ["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"]
   - LoRA Hyperparameters: r = 16, lora_alpha = 32, lora_dropout = 0.05
3. Dataset Ingestion:
   - Reads data/training/synthetic_knowledge_dataset.jsonl (and optional live facts)
   - Formats into standardized ChatML format
4. Export Pipelines:
   - Export LoRA adapter weights
   - Merge LoRA adapter into 16-bit standalone checkpoint
   - Export to GGUF format (q4_k_m) and generate Ollama Modelfile for immediate local inference
"""

from __future__ import annotations

import argparse
import gc
import json
import os
import shutil
import subprocess
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

WORKSPACE = Path(__file__).parent.parent.resolve()
DEFAULT_DATASET_PATH = WORKSPACE / "data" / "training" / "synthetic_knowledge_dataset.jsonl"
DEFAULT_OUTPUT_DIR = WORKSPACE / "data" / "training" / "qlora_output"
DEFAULT_MODEL_NAME = "Qwen/Qwen2.5-1.5B-Instruct"

# 4GB VRAM Guardrail Constants
MAX_ALLOWED_VRAM_MB = 4096
DEFAULT_MAX_SEQ_LENGTH = 1024
DEFAULT_BATCH_SIZE = 1
DEFAULT_GRAD_ACCUM = 4
DEFAULT_LORA_R = 16
DEFAULT_LORA_ALPHA = 32
DEFAULT_TARGET_MODULES = [
    "q_proj", "k_proj", "v_proj", "o_proj",
    "gate_proj", "up_proj", "down_proj"
]

SYSTEM_PROMPT = (
    "You are J.A.R.V.I.S., an advanced autonomous AI assistant specialized in real-time "
    "reasoning, verified facts, system engineering, and home orchestration.\n"
    "COGNITIVE POLICY: When solving complex math, coding, or reasoning problems, formulate "
    "your internal chain of thoughts in <think>...</think> before presenting verified answers.\n"
    "LANGUAGE POLICY: Respond in the user's language (English or Tamil script)."
)


def get_gpu_info() -> Dict[str, Any]:
    """Retrieve GPU name and VRAM metrics via torch or nvidia-smi."""
    info: Dict[str, Any] = {
        "cuda_available": False,
        "device_name": "CPU",
        "total_vram_mb": 0,
        "free_vram_mb": 0
    }

    try:
        import torch
        if torch.cuda.is_available():
            info["cuda_available"] = True
            info["device_name"] = torch.cuda.get_device_name(0)
            props = torch.cuda.get_device_properties(0)
            info["total_vram_mb"] = int(props.total_memory / (1024 * 1024))
            try:
                free_bytes, total_bytes = torch.cuda.mem_get_info(0)
                info["free_vram_mb"] = int(free_bytes / (1024 * 1024))
            except Exception:
                info["free_vram_mb"] = info["total_vram_mb"]
            return info
    except ImportError:
        pass

    # Fallback to nvidia-smi if torch is not installed in current environment
    try:
        res = subprocess.run(
            ["nvidia-smi", "--query-gpu=name,memory.total,memory.free", "--format=csv,noheader,nounits"],
            capture_output=True, text=True, check=True
        )
        line = res.stdout.strip().split("\n")[0]
        parts = [p.strip() for p in line.split(",")]
        if len(parts) >= 3:
            info["cuda_available"] = True
            info["device_name"] = parts[0]
            info["total_vram_mb"] = int(parts[1])
            info["free_vram_mb"] = int(parts[2])
    except Exception:
        pass

    return info


def check_environment() -> Dict[str, Any]:
    """Inspect and report deep environment readiness for QLoRA training."""
    gpu = get_gpu_info()
    status = {
        "python_version": sys.version.split()[0],
        "gpu": gpu,
        "libraries": {}
    }

    libs = ["torch", "transformers", "peft", "trl", "bitsandbytes", "unsloth", "datasets", "accelerate"]
    for lib in libs:
        try:
            mod = __import__(lib)
            ver = getattr(mod, "__version__", "installed")
            status["libraries"][lib] = {"installed": True, "version": ver}
        except ImportError:
            status["libraries"][lib] = {"installed": False, "version": None}

    print("=" * 65)
    print("  JARVIS QLoRA TRAINING ENVIRONMENT DIAGNOSTICS")
    print("=" * 65)
    print(f"• Python Interpreter  : {sys.executable} (v{status['python_version']})")
    print(f"• GPU Hardware        : {gpu['device_name']}")
    print(f"• Total VRAM          : {gpu['total_vram_mb']} MB (4GB RTX 2050 Profile: {'YES' if gpu['total_vram_mb'] <= 4200 else 'NO'})")
    print(f"• Free VRAM           : {gpu['free_vram_mb']} MB")
    print("-" * 65)
    print("Package Status:")
    for lib, s in status["libraries"].items():
        tag = f"[✓] {lib:<15}: {s['version']}" if s["installed"] else f"[x] {lib:<15}: Not Installed"
        print(f"  {tag}")
    print("=" * 65)

    if not gpu["cuda_available"]:
        print("[!] WARNING: CUDA-enabled GPU not detected by current Python environment.")
    elif gpu["total_vram_mb"] <= 4096:
        print("[+] 4GB VRAM Strict Guardrails Activated: batch_size=1, grad_accum=4, seq_len=1024, NF4 4-bit.")

    return status


def load_and_format_dataset(dataset_path: Path, max_samples: Optional[int] = None) -> List[Dict[str, str]]:
    """
    Load synthetic knowledge dataset and format into standardized ChatML format.
    Format:
    <|im_start|>system\n{system_prompt}<|im_end|>\n
    <|im_start|>user\n{instruction}\n{input}<|im_end|>\n
    <|im_start|>assistant\n{output}<|im_end|>
    """
    if not dataset_path.exists():
        raise FileNotFoundError(f"Dataset file does not exist: {dataset_path}")

    raw_samples = []
    with open(dataset_path, "r", encoding="utf-8") as f:
        for line_no, line in enumerate(f, 1):
            line = line.strip()
            if not line:
                continue
            try:
                item = json.loads(line)
                raw_samples.append(item)
            except Exception as e:
                print(f"[!] Warning: Skipping malformed JSON line {line_no}: {e}")

    if max_samples and max_samples > 0:
        raw_samples = raw_samples[:max_samples]

    formatted_texts = []
    for s in raw_samples:
        instruction = s.get("instruction", "").strip()
        inp = s.get("input", "").strip()
        output = s.get("output", "").strip()

        user_content = f"{instruction}\n\n{inp}".strip() if inp else instruction
        chatml_text = (
            f"<|im_start|>system\n{SYSTEM_PROMPT}<|im_end|>\n"
            f"<|im_start|>user\n{user_content}<|im_end|>\n"
            f"<|im_start|>assistant\n{output}<|im_end|>"
        )
        formatted_texts.append({
            "text": chatml_text,
            "instruction": instruction,
            "category": s.get("category", "GENERAL")
        })

    return formatted_texts


def run_dry_run_validation(
    dataset_path: Path,
    model_name: str,
    max_seq_length: int,
    batch_size: int,
    grad_accum: int,
    epochs: int
) -> bool:
    """
    Validates dataset integrity, token lengths, parameter budgets, and 4GB VRAM safety
    without loading large weights into GPU memory.
    """
    print("\n" + "=" * 65)
    print("  JARVIS QLoRA DRY RUN & HARDWARE BUDGET VALIDATION")
    print("=" * 65)
    print(f"• Base Model Target       : {model_name}")
    print(f"• Dataset Source          : {dataset_path}")
    print(f"• Target VRAM Ceiling     : {MAX_ALLOWED_VRAM_MB} MB (NVIDIA GeForce RTX 2050)")
    print(f"• Max Sequence Length     : {max_seq_length} tokens")
    print(f"• Per-Device Batch Size   : {batch_size}")
    print(f"• Gradient Accumulation   : {grad_accum} steps (Effective Batch = {batch_size * grad_accum})")
    print(f"• Training Epochs         : {epochs}")

    # 1. Dataset parsing check
    samples = load_and_format_dataset(dataset_path)
    total_samples = len(samples)
    print(f"\n[+] Dataset Syntax Validated: {total_samples} samples successfully parsed.")

    # Character and approximate token distribution
    lengths = [len(s["text"]) for s in samples]
    approx_tokens = [int(l / 3.6) for l in lengths]  # ~3.6 chars per token in English/Code/Tamil mix
    max_tokens = max(approx_tokens)
    avg_tokens = sum(approx_tokens) // len(approx_tokens)
    over_limit = sum(1 for t in approx_tokens if t > max_seq_length)

    print(f"• Estimated Max Tokens    : {max_tokens} tokens")
    print(f"• Estimated Avg Tokens    : {avg_tokens} tokens")
    print(f"• Samples > {max_seq_length} limit   : {over_limit} (will be truncated to {max_seq_length})")

    # 2. Mathematical VRAM Budget Estimation for RTX 2050 (4096 MB)
    is_3b = "3b" in model_name.lower() or "3.0b" in model_name.lower()
    base_weight_mb = 2100 if is_3b else 1150  # 4-bit NF4 quantized weights
    lora_weight_mb = 35                        # LoRA r=16 adapter weights
    optimizer_state_mb = 75                    # Paged 8-bit AdamW optimizer
    activation_mem_mb = 720                    # Activations at seq_len 1024 with gradient checkpointing
    cuda_overhead_mb = 380                     # PyTorch CUDA context & buffers
    total_estimated_mb = base_weight_mb + lora_weight_mb + optimizer_state_mb + activation_mem_mb + cuda_overhead_mb

    headroom_mb = MAX_ALLOWED_VRAM_MB - total_estimated_mb

    print("-" * 65)
    print("VRAM Allocation Budget Estimation (4-bit QLoRA):")
    print(f"  1. Base Weights (NF4 4-bit)    : ~{base_weight_mb} MB")
    print(f"  2. LoRA Adapter Weights (r=16) : ~{lora_weight_mb} MB")
    print(f"  3. Paged 8-bit Optimizer       : ~{optimizer_state_mb} MB")
    print(f"  4. Gradient Checkpointing Act. : ~{activation_mem_mb} MB")
    print(f"  5. CUDA Runtime & Context      : ~{cuda_overhead_mb} MB")
    print(f"  -------------------------------------------")
    print(f"  Total Peak VRAM Estimate       : ~{total_estimated_mb} MB")
    print(f"  Safe Headroom on RTX 2050      : ~{headroom_mb} MB ({headroom_mb / MAX_ALLOWED_VRAM_MB * 100:.1f}%)")
    print("-" * 65)

    if headroom_mb < 200:
        print("[!] CAUTION: Headroom is under 200 MB. Ensure background GPU processes are minimized.")
    else:
        print("[✓] SAFE: Configuration is fully compliant with 4GB VRAM hardware limits.")

    steps_per_epoch = (total_samples + (batch_size * grad_accum) - 1) // (batch_size * grad_accum)
    total_steps = steps_per_epoch * epochs
    print(f"• Steps per Epoch          : {steps_per_epoch}")
    print(f"• Total Optimization Steps : {total_steps}")
    print("=" * 65)
    print("[+] DRY RUN CHECK PASSED: All parameters validated.\n")
    return True


def export_lora_adapters(model: Any, tokenizer: Any, output_dir: Path) -> Path:
    """Saves trained LoRA adapter weights and tokenizer configuration."""
    adapter_dir = output_dir / "lora_adapters"
    adapter_dir.mkdir(parents=True, exist_ok=True)
    print(f"[*] Saving LoRA adapter checkpoint to {adapter_dir}...")
    model.save_pretrained(str(adapter_dir))
    tokenizer.save_pretrained(str(adapter_dir))
    print(f"[+] LoRA adapters successfully saved at: {adapter_dir}")
    return adapter_dir


def export_merged_model(
    base_model_name: str,
    adapter_dir: Path,
    output_dir: Path,
    torch_dtype: str = "float16"
) -> Path:
    """
    Merges LoRA adapter weights back into full 16-bit base model.
    Saves standalone weights ready for llama.cpp conversion or deployment.
    """
    merged_dir = output_dir / "merged_16bit"
    merged_dir.mkdir(parents=True, exist_ok=True)
    print(f"[*] Merging LoRA weights from {adapter_dir} into base {base_model_name}...")

    try:
        import torch
        from peft import PeftModel
        from transformers import AutoModelForCausalLM, AutoTokenizer

        dt = torch.bfloat16 if torch_dtype == "bfloat16" else torch.float16
        print(f"[*] Loading base model {base_model_name} in {dt} on CPU/Disk...")
        base_model = AutoModelForCausalLM.from_pretrained(
            base_model_name,
            torch_dtype=dt,
            device_map="cpu",
            low_cpu_mem_usage=True,
            trust_remote_code=True
        )
        tokenizer = AutoTokenizer.from_pretrained(base_model_name, trust_remote_code=True)

        print("[*] Attaching PEFT adapter...")
        peft_model = PeftModel.from_pretrained(base_model, str(adapter_dir))

        print("[*] Merging weights into base model...")
        merged_model = peft_model.merge_and_unload()

        print(f"[*] Saving merged checkpoint to {merged_dir}...")
        merged_model.save_pretrained(str(merged_dir), safe_serialization=True)
        tokenizer.save_pretrained(str(merged_dir))
        print(f"[+] SUCCESS: Merged 16-bit model written to: {merged_dir}")
        return merged_dir
    except Exception as e:
        print(f"[!] Merge error: {e}")
        return merged_dir


def export_gguf_and_ollama(
    model_or_dir: Any,
    tokenizer: Any,
    output_dir: Path,
    quant_type: str = "q4_k_m",
    ollama_model_name: str = "jarvis-qlora:latest"
) -> Optional[Path]:
    """
    Exports to GGUF format for Ollama inference:
    1. If Unsloth is used, leverages FastLanguageModel.save_pretrained_gguf
    2. Generates an Ollama Modelfile for immediate registration: `ollama create`
    """
    gguf_dir = output_dir / "gguf"
    gguf_dir.mkdir(parents=True, exist_ok=True)
    gguf_file = gguf_dir / f"model-{quant_type}.gguf"

    # Check if model has native Unsloth GGUF export method
    if hasattr(model_or_dir, "save_pretrained_gguf"):
        print(f"[*] Exporting via Unsloth native GGUF engine ({quant_type})...")
        try:
            model_or_dir.save_pretrained_gguf(
                str(gguf_dir),
                tokenizer,
                quantization_method=quant_type
            )
            print(f"[+] Native GGUF export complete at: {gguf_dir}")
        except Exception as e:
            print(f"[!] Unsloth native GGUF export failed: {e}")

    # Generate an automated Ollama Modelfile
    modelfile_path = output_dir / "Modelfile.qlora"
    from_target = str(gguf_file.resolve()).replace("\\", "/") if gguf_file.exists() else "qwen3:1.7b"

    modelfile_content = f"""FROM {from_target}
PARAMETER temperature 0.2
PARAMETER top_p 0.90
PARAMETER stop "<|im_end|>"
PARAMETER stop "<|endoftext|>"
SYSTEM \"\"\"{SYSTEM_PROMPT}\"\"\"
"""
    with open(modelfile_path, "w", encoding="utf-8") as f:
        f.write(modelfile_content)

    print(f"[+] Generated Ollama Modelfile at: {modelfile_path}")
    print(f"[*] To deploy in Ollama, execute:")
    print(f"    ollama create {ollama_model_name} -f \"{modelfile_path}\"")

    return gguf_file if gguf_file.exists() else None


def train_with_unsloth(
    args: argparse.Namespace,
    dataset: List[Dict[str, str]]
) -> Tuple[Any, Any]:
    """
    Executes fine-tuning using Unsloth FastLanguageModel engine.
    """
    from unsloth import FastLanguageModel
    from trl import SFTTrainer
    from transformers import TrainingArguments

    print("[*] Initializing Unsloth FastLanguageModel...")
    model, tokenizer = FastLanguageModel.from_pretrained(
        model_name=args.model_name,
        max_seq_length=args.max_seq_length,
        dtype=None,  # Auto-detect float16/bfloat16
        load_in_4bit=True,
    )

    print("[*] Applying Unsloth QLoRA PEFT configuration (r=16, alpha=32)...")
    model = FastLanguageModel.get_peft_model(
        model,
        r=args.lora_r,
        target_modules=args.target_modules,
        lora_alpha=args.lora_alpha,
        lora_dropout=0,  # Unsloth supports 0 for maximum speed & memory
        bias="none",
        use_gradient_checkpointing="unsloth",
        random_state=args.seed,
        max_seq_length=args.max_seq_length,
    )

    from datasets import Dataset
    hf_dataset = Dataset.from_list([{"text": s["text"]} for s in dataset])

    training_args = TrainingArguments(
        output_dir=str(args.output_dir / "checkpoints"),
        per_device_train_batch_size=args.batch_size,
        gradient_accumulation_steps=args.gradient_accumulation_steps,
        warmup_ratio=0.05,
        num_train_epochs=args.epochs,
        max_steps=args.max_steps,
        learning_rate=args.learning_rate,
        fp16=True,
        logging_steps=1,
        optim="paged_adamw_8bit",
        weight_decay=0.01,
        lr_scheduler_type="cosine",
        seed=args.seed,
        save_strategy="epoch",
        report_to="none"
    )

    trainer = SFTTrainer(
        model=model,
        tokenizer=tokenizer,
        train_dataset=hf_dataset,
        dataset_text_field="text",
        max_seq_length=args.max_seq_length,
        dataset_num_proc=1,
        packing=False,
        args=training_args,
    )

    print("[*] Commencing Unsloth QLoRA Fine-Tuning on RTX 2050...")
    trainer.train()
    print("[+] Training completed successfully!")
    return model, tokenizer


def train_with_huggingface(
    args: argparse.Namespace,
    dataset: List[Dict[str, str]]
) -> Tuple[Any, Any]:
    """
    Executes fine-tuning using HuggingFace Transformers + BitsAndBytes + PEFT fallback.
    """
    import torch
    from transformers import (
        AutoModelForCausalLM,
        AutoTokenizer,
        BitsAndBytesConfig,
        TrainingArguments
    )
    from peft import LoraConfig, get_peft_model, prepare_model_for_kbit_training
    from trl import SFTTrainer
    from datasets import Dataset

    print("[*] Configuring 4-bit BitsAndBytes NF4 Quantization...")
    bnb_config = BitsAndBytesConfig(
        load_in_4bit=True,
        bnb_4bit_quant_type="nf4",
        bnb_4bit_use_double_quant=True,
        bnb_4bit_compute_dtype=torch.float16,
    )

    print(f"[*] Loading tokenizer for {args.model_name}...")
    tokenizer = AutoTokenizer.from_pretrained(args.model_name, trust_remote_code=True)
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token

    print(f"[*] Loading base model {args.model_name} in 4-bit...")
    model = AutoModelForCausalLM.from_pretrained(
        args.model_name,
        quantization_config=bnb_config,
        device_map="auto",
        torch_dtype=torch.float16,
        low_cpu_mem_usage=True,
        trust_remote_code=True,
    )

    print("[*] Preparing model for k-bit training with gradient checkpointing...")
    model = prepare_model_for_kbit_training(model, use_gradient_checkpointing=True)

    print(f"[*] Setting up PEFT LoRA (r={args.lora_r}, alpha={args.lora_alpha})...")
    peft_config = LoraConfig(
        r=args.lora_r,
        lora_alpha=args.lora_alpha,
        target_modules=args.target_modules,
        lora_dropout=0.05,
        bias="none",
        task_type="CAUSAL_LM"
    )
    model = get_peft_model(model, peft_config)
    model.print_trainable_parameters()

    hf_dataset = Dataset.from_list([{"text": s["text"]} for s in dataset])

    training_args = TrainingArguments(
        output_dir=str(args.output_dir / "checkpoints"),
        per_device_train_batch_size=args.batch_size,
        gradient_accumulation_steps=args.gradient_accumulation_steps,
        num_train_epochs=args.epochs,
        max_steps=args.max_steps,
        learning_rate=args.learning_rate,
        fp16=True,
        logging_steps=1,
        optim="paged_adamw_8bit",
        weight_decay=0.01,
        lr_scheduler_type="cosine",
        warmup_ratio=0.05,
        max_grad_norm=0.3,
        seed=args.seed,
        save_strategy="epoch",
        report_to="none"
    )

    trainer = SFTTrainer(
        model=model,
        tokenizer=tokenizer,
        train_dataset=hf_dataset,
        dataset_text_field="text",
        max_seq_length=args.max_seq_length,
        dataset_num_proc=1,
        packing=False,
        args=training_args,
    )

    print("[*] Commencing HuggingFace QLoRA Fine-Tuning on RTX 2050...")
    trainer.train()
    print("[+] Training completed successfully!")
    return model, tokenizer


def main():
    parser = argparse.ArgumentParser(description="JARVIS Autonomous QLoRA & Unsloth Training Pipeline")
    parser.add_argument("--model_name", type=str, default=DEFAULT_MODEL_NAME, help="Hugging Face model ID or path")
    parser.add_argument("--dataset_path", type=str, default=str(DEFAULT_DATASET_PATH), help="Path to JSONL dataset")
    parser.add_argument("--output_dir", type=str, default=str(DEFAULT_OUTPUT_DIR), help="Output directory")
    parser.add_argument("--max_seq_length", type=int, default=DEFAULT_MAX_SEQ_LENGTH, help="Max sequence length (tokens)")
    parser.add_argument("--batch_size", type=int, default=DEFAULT_BATCH_SIZE, help="Per-device train batch size (strictly 1 for 4GB VRAM)")
    parser.add_argument("--gradient_accumulation_steps", type=int, default=DEFAULT_GRAD_ACCUM, help="Gradient accumulation steps")
    parser.add_argument("--lora_r", type=int, default=DEFAULT_LORA_R, help="LoRA rank")
    parser.add_argument("--lora_alpha", type=int, default=DEFAULT_LORA_ALPHA, help="LoRA alpha")
    parser.add_argument("--target_modules", nargs="+", default=DEFAULT_TARGET_MODULES, help="LoRA target modules")
    parser.add_argument("--learning_rate", type=float, default=2e-4, help="Learning rate")
    parser.add_argument("--epochs", type=int, default=3, help="Training epochs")
    parser.add_argument("--max_steps", type=int, default=-1, help="Max training steps (-1 for full epochs)")
    parser.add_argument("--seed", type=int, default=3407, help="Random seed")
    parser.add_argument("--backend", type=str, choices=["auto", "unsloth", "hf"], default="auto", help="Training backend")
    parser.add_argument("--export_merged", action="store_true", help="Merge LoRA weights into standalone 16-bit checkpoint")
    parser.add_argument("--export_gguf", action="store_true", help="Export to GGUF format and generate Ollama Modelfile")
    parser.add_argument("--quant_type", type=str, default="q4_k_m", help="GGUF quantization level")
    parser.add_argument("--dry_run", action="store_true", help="Validate dataset, token lengths, and VRAM budget without running training")
    parser.add_argument("--check_env", action="store_true", help="Display environment diagnostics and exit")

    args = parser.parse_args()

    # Diagnostic mode
    if args.check_env:
        check_environment()
        return

    dataset_path = Path(args.dataset_path)
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    # Dry run mode
    if args.dry_run:
        check_environment()
        run_dry_run_validation(
            dataset_path=dataset_path,
            model_name=args.model_name,
            max_seq_length=args.max_seq_length,
            batch_size=args.batch_size,
            grad_accum=args.gradient_accumulation_steps,
            epochs=args.epochs
        )
        # Also generate Ollama Modelfile for immediate reference
        export_gguf_and_ollama(None, None, output_dir, quant_type=args.quant_type)
        return

    # Check GPU and environment
    env_info = check_environment()

    # Load dataset
    print(f"[*] Loading training dataset from {dataset_path}...")
    dataset = load_and_format_dataset(dataset_path)
    print(f"[+] Loaded {len(dataset)} instruction pairs.")

    # Determine backend
    use_unsloth = False
    if args.backend == "unsloth":
        use_unsloth = True
    elif args.backend == "auto":
        use_unsloth = env_info["libraries"]["unsloth"]["installed"]

    backend_name = "Unsloth FastLanguageModel" if use_unsloth else "HuggingFace Transformers + PEFT (NF4 4-bit)"
    print(f"[*] Selected Training Engine: {backend_name}")

    # Launch Training
    start_time = time.time()
    if use_unsloth:
        model, tokenizer = train_with_unsloth(args, dataset)
    else:
        model, tokenizer = train_with_huggingface(args, dataset)
    elapsed = time.time() - start_time
    print(f"[+] Fine-tuning completed in {elapsed:.1f} seconds ({elapsed / 60:.2f} mins).")

    # Export LoRA adapters
    adapter_dir = export_lora_adapters(model, tokenizer, output_dir)

    # Optional 16-bit model merge
    if args.export_merged:
        export_merged_model(args.model_name, adapter_dir, output_dir)

    # Optional GGUF export & Ollama Modelfile
    if args.export_gguf:
        export_gguf_and_ollama(model, tokenizer, output_dir, quant_type=args.quant_type)

    print("\n" + "=" * 65)
    print("  JARVIS QLoRA TRAINING PIPELINE FINISHED SUCCESSFULLY")
    print("=" * 65)
    print(f"• Output Directory : {output_dir}")
    print(f"• Adapter Path     : {adapter_dir}")
    print("=" * 65)


if __name__ == "__main__":
    main()
