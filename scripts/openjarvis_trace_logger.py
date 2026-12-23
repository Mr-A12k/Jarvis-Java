#!/usr/bin/env python3
"""
OpenJarvis Agent Trace Logger & Ground-Truth Evaluation Engine
=============================================================
Incorporate OpenJarvis autonomous agent concepts:
1. Records fine-grained agent execution traces to data/training/agent_traces.jsonl:
   - user prompt, response, latency_ms, tokens_evaluated (prompt & completion tokens)
   - tokens_per_second, model_used, status (SUCCESS/FAILURE/TIMEOUT/ERROR)
   - hardware energy estimates (Joules based on RTX 2050 TDP profile)
   - strict time constraints and deadline adherence tracking (real-time SLA)
   - factual accuracy, reasoning tags (<think>), and evaluation metrics
2. Ground-Truth Evaluation Engine:
   - Benchmark evaluation against ground-truth verified datasets (e.g. synthetic_knowledge_dataset.jsonl)
   - Entity & keyword recall, numerical precision, and language policy verification
   - Autonomous export of high-scoring traces to SFT fine-tuning datasets for continuous self-improvement
"""

from __future__ import annotations

import argparse
import datetime
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
import uuid
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

WORKSPACE = Path(__file__).parent.parent.resolve()
DEFAULT_TRACES_PATH = WORKSPACE / "data" / "training" / "agent_traces.jsonl"
DEFAULT_BENCHMARK_PATH = WORKSPACE / "data" / "training" / "synthetic_knowledge_dataset.jsonl"

# Typical power profile for NVIDIA GeForce RTX 2050 Laptop GPU (TDP ~35W-50W)
DEFAULT_GPU_TDP_WATTS = 50.0

@dataclass
class ExecutionTrace:
    trace_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    timestamp: str = field(default_factory=lambda: datetime.datetime.now(datetime.timezone.utc).isoformat())
    user_prompt: str = ""
    response: str = ""
    latency_ms: float = 0.0
    tokens_evaluated: int = 0
    prompt_tokens: int = 0
    completion_tokens: int = 0
    tokens_per_second: float = 0.0
    model_used: str = "unknown"
    status: str = "SUCCESS"  # SUCCESS, FAILURE, TIMEOUT, ERROR
    error_message: Optional[str] = None
    time_constraint_ms: Optional[float] = None
    deadline_met: bool = True
    energy_est_joules: float = 0.0
    eval_score: Optional[float] = None
    eval_details: Optional[Dict[str, Any]] = None
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> ExecutionTrace:
        return cls(**{k: v for k, v in data.items() if k in cls.__dataclass_fields__})


class OpenJarvisTraceLogger:
    """
    OpenJarvis execution trace logger and dataset synthesizer.
    Logs each model invocation and agent interaction for performance monitoring
    and continuous model training.
    """

    def __init__(
        self,
        trace_file: Optional[Path] = None,
        gpu_tdp_watts: float = DEFAULT_GPU_TDP_WATTS
    ):
        self.trace_file = Path(trace_file) if trace_file else DEFAULT_TRACES_PATH
        self.gpu_tdp_watts = gpu_tdp_watts
        self.trace_file.parent.mkdir(parents=True, exist_ok=True)

    def estimate_energy_joules(self, latency_ms: float) -> float:
        """
        Estimate energy consumed in Joules during inference:
        Energy (Joules) = Power (Watts) * Time (Seconds)
        """
        seconds = max(0.0, latency_ms / 1000.0)
        return round(self.gpu_tdp_watts * seconds, 4)

    def log_trace(
        self,
        user_prompt: str,
        response: str,
        latency_ms: float,
        tokens_evaluated: int = 0,
        prompt_tokens: int = 0,
        completion_tokens: int = 0,
        model_used: str = "jarvis-researcher:latest",
        status: str = "SUCCESS",
        error_message: Optional[str] = None,
        time_constraint_ms: Optional[float] = None,
        energy_est_joules: Optional[float] = None,
        eval_score: Optional[float] = None,
        eval_details: Optional[Dict[str, Any]] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> ExecutionTrace:
        """
        Records an execution trace with latency, tokens, energy, and accuracy score.
        """
        if tokens_evaluated == 0 and (prompt_tokens > 0 or completion_tokens > 0):
            tokens_evaluated = prompt_tokens + completion_tokens

        sec = max(0.001, latency_ms / 1000.0)
        tps = round(completion_tokens / sec, 2) if completion_tokens > 0 else (
            round(tokens_evaluated / sec, 2) if tokens_evaluated > 0 else 0.0
        )

        deadline_met = True
        if time_constraint_ms is not None and time_constraint_ms > 0:
            deadline_met = latency_ms <= time_constraint_ms

        if energy_est_joules is None:
            energy_est_joules = self.estimate_energy_joules(latency_ms)

        trace = ExecutionTrace(
            user_prompt=user_prompt,
            response=response,
            latency_ms=round(latency_ms, 2),
            tokens_evaluated=tokens_evaluated,
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            tokens_per_second=tps,
            model_used=model_used,
            status=status,
            error_message=error_message,
            time_constraint_ms=time_constraint_ms,
            deadline_met=deadline_met,
            energy_est_joules=energy_est_joules,
            eval_score=eval_score,
            eval_details=eval_details,
            metadata=metadata or {}
        )

        with open(self.trace_file, "a", encoding="utf-8") as f:
            f.write(json.dumps(trace.to_dict(), ensure_ascii=False) + "\n")

        return trace

    def load_traces(
        self,
        limit: Optional[int] = None,
        model: Optional[str] = None,
        status: Optional[str] = None
    ) -> List[ExecutionTrace]:
        """
        Load historical traces with optional filtering.
        """
        traces = []
        if not self.trace_file.exists():
            return traces

        with open(self.trace_file, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    data = json.loads(line)
                    if model and data.get("model_used") != model:
                        continue
                    if status and data.get("status") != status:
                        continue
                    traces.append(ExecutionTrace.from_dict(data))
                except Exception:
                    continue

        if limit and limit > 0:
            return traces[-limit:]
        return traces

    def get_summary_metrics(self) -> Dict[str, Any]:
        """
        Compute aggregate analytics from stored execution traces.
        """
        traces = self.load_traces()
        if not traces:
            return {
                "total_traces": 0,
                "success_count": 0,
                "failure_count": 0,
                "accuracy_pct": 0.0,
                "avg_latency_ms": 0.0,
                "median_latency_ms": 0.0,
                "avg_tokens_per_sec": 0.0,
                "sla_adherence_pct": 0.0,
                "total_energy_joules": 0.0
            }

        total = len(traces)
        successes = sum(1 for t in traces if t.status == "SUCCESS")
        failures = sum(1 for t in traces if t.status != "SUCCESS")
        latencies = [t.latency_ms for t in traces]
        tps_list = [t.tokens_per_second for t in traces if t.tokens_per_second > 0]
        eval_scores = [t.eval_score for t in traces if t.eval_score is not None]
        sla_met = sum(1 for t in traces if t.deadline_met)
        total_energy = sum(t.energy_est_joules for t in traces)

        latencies.sort()
        median_lat = latencies[total // 2] if latencies else 0.0

        return {
            "total_traces": total,
            "success_count": successes,
            "failure_count": failures,
            "avg_accuracy_pct": round(sum(eval_scores) / len(eval_scores) * 100, 2) if eval_scores else round(successes / total * 100, 2),
            "avg_latency_ms": round(sum(latencies) / total, 2),
            "median_latency_ms": round(median_lat, 2),
            "avg_tokens_per_sec": round(sum(tps_list) / len(tps_list), 2) if tps_list else 0.0,
            "sla_adherence_pct": round((sla_met / total) * 100, 2),
            "total_energy_joules": round(total_energy, 2),
            "total_energy_watt_hours": round(total_energy / 3600.0, 4)
        }

    def export_traces_to_training_dataset(
        self,
        output_path: Path,
        min_eval_score: float = 0.70,
        only_success: bool = True
    ) -> int:
        """
        OpenJarvis Self-Improvement Loop:
        Extracts verified high-quality traces and exports them into JSONL SFT training format.
        """
        traces = self.load_traces()
        candidates = []
        for t in traces:
            if only_success and t.status != "SUCCESS":
                continue
            if t.eval_score is not None and t.eval_score < min_eval_score:
                continue
            if not t.user_prompt or not t.response:
                continue

            # Clean response of trailing error artifacts
            clean_resp = t.response.strip()
            candidates.append({
                "instruction": t.user_prompt.strip(),
                "input": "",
                "output": clean_resp,
                "metadata": {
                    "source": "openjarvis_trace",
                    "model_used": t.model_used,
                    "latency_ms": t.latency_ms,
                    "eval_score": t.eval_score
                }
            })

        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        with open(output_path, "w", encoding="utf-8") as f:
            for item in candidates:
                f.write(json.dumps(item, ensure_ascii=False) + "\n")

        return len(candidates)


# =============================================================================
# Ground-Truth Benchmark Evaluator
# =============================================================================

CATEGORY_MODEL_MAP: Dict[str, str] = {
    "DSA_LEETCODE": "jarvis-coder:latest",
    "SPRING_BOOT_3": "jarvis-coder:latest",
    "CODE_DEBUG": "jarvis-coder:latest",
    "CODE_ENGINEERING": "jarvis-coder:latest",
    "MATH_REASONING": "jarvis-reasoner:latest",
    "LOGIC": "jarvis-reasoner:latest",
    "DISCRETE_MATH": "jarvis-reasoner:latest",
    "SPOKEN_TAMIL": "jarvis-general:latest",
    "TAMIL_LANGUAGE": "jarvis-general:latest",
    "TAMIL_TECHNICAL": "jarvis-general:latest",
    "SYSTEM_ORCHESTRATION": "jarvis-general:latest",
    "GENERAL_ASSISTANT": "jarvis-general:latest",
    "FACTUAL_RIGOR": "jarvis-researcher:latest",
    "GROUNDED_FACTS": "jarvis-researcher:latest",
    "FINANCIAL_ANALYSIS": "jarvis-researcher:latest",
    "SMART_HOME_IOT": "jarvis-researcher:latest",
}

def query_ollama(
    prompt: str,
    model: str = "jarvis-researcher:latest",
    system_prompt: Optional[str] = None,
    host: str = "http://127.0.0.1:11434",
    timeout_sec: float = 60.0,
    num_predict: int = 768,
    think: Optional[bool] = None
) -> Dict[str, Any]:
    """
    Query the local Ollama daemon via its HTTP API.
    Returns response text, thinking block, token counts, and latency.
    """
    url = f"{host.rstrip('/')}/api/generate"
    options: Dict[str, Any] = {
        "temperature": 0.2,
        "top_p": 0.9,
        "num_predict": num_predict
    }
    payload: Dict[str, Any] = {
        "model": model,
        "prompt": prompt,
        "stream": False,
        "options": options
    }
    if system_prompt:
        payload["system"] = system_prompt
    if think is not None:
        payload["think"] = think

    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"})

    start_time = time.perf_counter()
    try:
        with urllib.request.urlopen(req, timeout=timeout_sec) as resp:
            elapsed_ms = (time.perf_counter() - start_time) * 1000.0
            resp_body = resp.read().decode("utf-8")
            parsed = json.loads(resp_body)

            total_ns = parsed.get("total_duration", 0)
            eval_count = parsed.get("eval_count", 0)
            prompt_eval_count = parsed.get("prompt_eval_count", 0)
            thinking = parsed.get("thinking", "")
            response_text = parsed.get("response", "")

            # If thinking is returned separately or embedded in <think>
            if not thinking and "<think>" in response_text and "</think>" in response_text:
                m = re.search(r"<think>(.*?)</think>", response_text, re.DOTALL)
                if m:
                    thinking = m.group(1).strip()

            # If response is empty but thinking produced content, fallback to thinking content
            if not response_text.strip() and thinking.strip():
                response_text = thinking

            return {
                "success": True,
                "response": response_text,
                "thinking": thinking,
                "latency_ms": elapsed_ms,
                "total_duration_ns": total_ns,
                "prompt_tokens": prompt_eval_count,
                "completion_tokens": eval_count,
                "total_tokens": prompt_eval_count + eval_count,
                "error": None
            }
    except Exception as e:
        elapsed_ms = (time.perf_counter() - start_time) * 1000.0
        return {
            "success": False,
            "response": "",
            "thinking": "",
            "latency_ms": elapsed_ms,
            "total_duration_ns": 0,
            "prompt_tokens": 0,
            "completion_tokens": 0,
            "total_tokens": 0,
            "error": str(e)
        }


def extract_key_terms(text: str) -> List[str]:
    """
    Extract salient factual terms, numbers, dates, formulas, and symbols from ground truth.
    """
    # Find numbers, currency amounts (₹, $), percentages, dates, and capitalized terms
    tokens = []
    # Math / formulas / numbers / currency
    patterns = [
        r"[₹\$€]\s*[\d,]+(?:\.\d+)?",          # Currency
        r"\d+(?:\.\d+)?%",                    # Percentages
        r"\b\d{4}\b",                         # Years
        r"\b\d+(?:,\d+)*(?:\.\d+)?\b",        # General numbers
        r"[A-Z][a-zA-Z0-9_\-]+",              # Proper nouns / technical identifiers
        r"O\([^\)]+\)",                        # Big-O complexity
    ]
    for p in patterns:
        matches = re.findall(p, text)
        tokens.extend(matches)

    # Unique filtered terms (length >= 2, non-trivial)
    clean_terms = []
    seen = set()
    stopwords = {"The", "This", "That", "Where", "When", "What", "Which", "With", "From", "Into", "Have", "Been", "Does"}
    for t in tokens:
        st = t.strip()
        if len(st) >= 2 and st not in stopwords and st.lower() not in seen:
            seen.add(st.lower())
            clean_terms.append(st)

    return clean_terms


def compute_ground_truth_accuracy(
    prediction: str,
    ground_truth: str,
    category: str = "GENERAL"
) -> Tuple[float, Dict[str, Any]]:
    """
    Measures response accuracy against ground-truth benchmark output:
    - Entity and keyword recall
    - Crucial numbers / currency / dates match
    - Format and structural integrity (e.g. code blocks, LaTeX math, Tamil script)
    """
    pred_clean = prediction.lower()
    gt_clean = ground_truth.lower()

    details: Dict[str, Any] = {
        "category": category,
        "key_terms_checked": 0,
        "key_terms_found": 0,
        "key_term_recall": 0.0,
        "formatting_checks": {},
        "penalties": 0.0,
        "raw_score": 0.0
    }

    if not prediction.strip():
        return 0.0, details

    # 1. Salient terms check
    terms = extract_key_terms(ground_truth)
    if terms:
        found = sum(1 for t in terms if t.lower() in pred_clean)
        recall = found / len(terms)
        details["key_terms_checked"] = len(terms)
        details["key_terms_found"] = found
        details["key_term_recall"] = round(recall, 3)
    else:
        recall = 0.8  # Fallback if no specific keywords extracted

    # 2. Category-specific formatting & reasoning verification
    score = recall * 0.75  # 75% weight on factual terms

    # Coding check
    if category == "CODE_ENGINEERING" or "```" in ground_truth:
        has_code = "```" in prediction
        details["formatting_checks"]["has_code_block"] = has_code
        if has_code:
            score += 0.25
        else:
            score -= 0.15

    # Math reasoning check
    elif category == "MATH_REASONING" or ("$" in ground_truth or "\\int" in ground_truth):
        has_math = any(sym in prediction for sym in ["$", "\\", "=", "+", "*", "/"])
        details["formatting_checks"]["has_math_symbols"] = has_math
        if has_math:
            score += 0.25

    # Tamil language check
    elif category == "TAMIL_LANGUAGE" or any(ord(c) >= 0x0B80 and ord(c) <= 0x0BFF for c in ground_truth):
        has_tamil = any(ord(c) >= 0x0B80 and ord(c) <= 0x0BFF for c in prediction)
        details["formatting_checks"]["has_tamil_script"] = has_tamil
        if has_tamil:
            score += 0.25
        else:
            score = 0.0  # Violation of language policy!

    else:
        # General response completeness
        length_ratio = min(1.0, len(prediction) / max(1, len(ground_truth) * 0.3))
        score += 0.25 * length_ratio

    final_score = max(0.0, min(1.0, round(score, 3)))
    details["raw_score"] = final_score
    return final_score, details


def evaluate_ground_truth(
    benchmark_path: Optional[Path] = None,
    model_name: str = "jarvis-researcher:latest",
    ollama_host: str = "http://127.0.0.1:11434",
    max_samples: Optional[int] = None,
    time_constraint_ms: float = 8000.0,
    min_pass_score: float = 0.60
) -> Dict[str, Any]:
    """
    Executes a formal OpenJarvis ground-truth benchmark suite:
    - Iterates over dataset questions
    - Evaluates model inferences
    - Logs execution traces to data/training/agent_traces.jsonl
    - Returns comprehensive summary statistics
    """
    benchmark_file = Path(benchmark_path) if benchmark_path else DEFAULT_BENCHMARK_PATH
    if not benchmark_file.exists():
        raise FileNotFoundError(f"Benchmark dataset not found at: {benchmark_file}")

    samples = []
    with open(benchmark_file, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                try:
                    samples.append(json.loads(line))
                except Exception:
                    pass

    if max_samples and max_samples > 0:
        samples = samples[:max_samples]

    print(f"[*] OpenJarvis Evaluation Suite Initiated")
    print(f"    - Model Target        : {model_name}")
    print(f"    - Benchmark Dataset   : {benchmark_file} ({len(samples)} items)")
    print(f"    - Latency Constraint  : {time_constraint_ms} ms (SLA)")
    print(f"    - Min Pass Threshold  : {min_pass_score * 100:.0f}%")
    print("-" * 65)

    logger = OpenJarvisTraceLogger()
    results = []
    passed = 0

    for idx, sample in enumerate(samples, 1):
        instruction = sample.get("instruction", "")
        ground_truth = sample.get("output", "")
        category = sample.get("category", "GENERAL")
        inp = sample.get("input", "")

        full_prompt = f"{instruction}\n{inp}".strip() if inp else instruction

        print(f"[{idx}/{len(samples)}] Category: {category} | Query: {instruction[:60]}...")

        # Determine specialized target model by MoSM category unless explicitly overridden
        active_model = model_name
        if model_name in ["auto", "jarvis-researcher:latest"] and category in CATEGORY_MODEL_MAP:
            active_model = CATEGORY_MODEL_MAP[category]

        think_param = None if "reasoner" in active_model else False

        # Query local Ollama model
        ollama_res = query_ollama(
            prompt=full_prompt,
            model=active_model,
            host=ollama_host,
            think=think_param,
            num_predict=1024 if "reasoner" in active_model else 768
        )

        if not ollama_res["success"]:
            print(f"    [!] Error querying model: {ollama_res['error']}")
            trace = logger.log_trace(
                user_prompt=full_prompt,
                response="",
                latency_ms=ollama_res["latency_ms"],
                model_used=active_model,
                status="ERROR",
                error_message=ollama_res["error"],
                time_constraint_ms=time_constraint_ms,
                eval_score=0.0
            )
            results.append({"index": idx, "score": 0.0, "status": "ERROR", "category": category})
            continue

        resp_text = ollama_res["response"]
        latency_ms = ollama_res["latency_ms"]
        tokens_evaluated = ollama_res["total_tokens"]

        # Calculate Accuracy Score against ground truth
        score, details = compute_ground_truth_accuracy(
            prediction=resp_text,
            ground_truth=ground_truth,
            category=category
        )

        is_success = score >= min_pass_score
        status_label = "SUCCESS" if is_success else "FAILURE"
        if is_success:
            passed += 1

        # Log trace into agent_traces.jsonl
        trace = logger.log_trace(
            user_prompt=full_prompt,
            response=resp_text,
            latency_ms=latency_ms,
            tokens_evaluated=tokens_evaluated,
            prompt_tokens=ollama_res["prompt_tokens"],
            completion_tokens=ollama_res["completion_tokens"],
            model_used=active_model,
            status=status_label,
            time_constraint_ms=time_constraint_ms,
            eval_score=score,
            eval_details=details,
            metadata={
                "benchmark_category": category,
                "has_thinking": bool(ollama_res.get("thinking")),
                "thinking_length": len(ollama_res.get("thinking", ""))
            }
        )

        print(f"    -> Score: {score * 100:.1f}% | Latency: {latency_ms:.0f}ms | Tokens: {tokens_evaluated} ({trace.tokens_per_second} tps) | Status: {status_label}")
        results.append({
            "index": idx,
            "category": category,
            "score": score,
            "status": status_label,
            "latency_ms": latency_ms,
            "tokens_per_sec": trace.tokens_per_second,
            "energy_joules": trace.energy_est_joules
        })

    total_eval = len(results)
    avg_score = sum(r["score"] for r in results) / max(1, total_eval)
    pass_rate = (passed / max(1, total_eval)) * 100

    print("=" * 65)
    print("  OPENJARVIS BENCHMARK EVALUATION SUMMARY")
    print("=" * 65)
    print(f"- Total Evaluated      : {total_eval}")
    print(f"- Passed (>= {min_pass_score * 100:.0f}%)    : {passed} / {total_eval} ({pass_rate:.1f}%)")
    print(f"- Average Factual Score: {avg_score * 100:.1f}%")
    print(f"- Trace Log File       : {logger.trace_file}")
    print("=" * 65)

    return {
        "total_evaluated": total_eval,
        "passed": passed,
        "pass_rate_pct": round(pass_rate, 2),
        "avg_score_pct": round(avg_score * 100, 2),
        "results": results
    }


def main():
    parser = argparse.ArgumentParser(description="OpenJarvis Agent Trace Logger & Evaluator")
    parser.add_argument("--evaluate", action="store_true", help="Run ground-truth evaluation suite against local model")
    parser.add_argument("--benchmark", type=str, default=str(DEFAULT_BENCHMARK_PATH), help="Path to benchmark JSONL")
    parser.add_argument("--model", type=str, default="jarvis-researcher:latest", help="Model to evaluate")
    parser.add_argument("--max_samples", type=int, default=None, help="Limit number of evaluation samples")
    parser.add_argument("--time_limit", type=float, default=8000.0, help="SLA time constraint per query (ms)")
    parser.add_argument("--stats", action="store_true", help="Display summary metrics of recorded agent traces")
    parser.add_argument("--export_sft", type=str, default="", help="Export high-scoring traces to SFT dataset path")
    parser.add_argument("--test_log", action="store_true", help="Log a synthetic test trace to verify logger")

    args = parser.parse_args()
    logger = OpenJarvisTraceLogger()

    if args.test_log:
        t = logger.log_trace(
            user_prompt="Who is the Missile Man of India?",
            response="Dr. A.P.J. Abdul Kalam is widely known as the Missile Man of India.",
            latency_ms=1240.5,
            tokens_evaluated=85,
            prompt_tokens=35,
            completion_tokens=50,
            model_used=args.model,
            status="SUCCESS",
            time_constraint_ms=args.time_limit,
            eval_score=0.95
        )
        print(f"[+] Successfully logged test trace ID: {t.trace_id}")
        print(json.dumps(t.to_dict(), indent=2, ensure_ascii=False))
        return

    if args.stats:
        metrics = logger.get_summary_metrics()
        print("=" * 60)
        print("  OPENJARVIS AGENT TRACE METRICS")
        print("=" * 60)
        for k, v in metrics.items():
            print(f"  • {k.replace('_', ' ').capitalize():<26}: {v}")
        print("=" * 60)
        return

    if args.export_sft:
        out_p = Path(args.export_sft)
        count = logger.export_traces_to_training_dataset(out_p)
        print(f"[+] Exported {count} verified SFT training pairs to: {out_p}")
        return

    if args.evaluate:
        evaluate_ground_truth(
            benchmark_path=Path(args.benchmark),
            model_name=args.model,
            max_samples=args.max_samples,
            time_constraint_ms=args.time_limit
        )
        return

    # Default action if no flags provided: show stats or help
    metrics = logger.get_summary_metrics()
    if metrics["total_traces"] > 0:
        print("OpenJarvis Trace Logger active. Stored traces:", metrics["total_traces"])
        print("Run with --evaluate to benchmark models or --stats for metrics.")
    else:
        print("OpenJarvis Trace Logger initialized. Run with --evaluate, --stats, or --test_log.")


if __name__ == "__main__":
    main()
