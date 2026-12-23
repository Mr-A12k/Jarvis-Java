"""
JARVIS High-Accuracy Knowledge Dataset Synthesizer (Scaling to 800+ Expert Samples)
Generates an extensive, verified dataset across DSA, Distributed Systems, Spring Boot 3.5,
Deep Mathematical Proofs with <think>, Security & Cryptography, Spoken Tamil,
Financial Analysis & Quantitative Trading, Smart Home IoT, and Factual Rigor.
"""

import sys
import json
from pathlib import Path
from collections import Counter

# Ensure scripts directory is in python path for knowledge modules
SCRIPTS_DIR = Path(__file__).parent.resolve()
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

# Base Knowledge Modules (446 samples)
from knowledge.dsa_leetcode import get_dsa_samples
from knowledge.spring_boot import get_spring_boot_samples
from knowledge.math_reasoning import get_math_samples
from knowledge.spoken_tamil import get_tamil_samples
from knowledge.financial_analysis import get_financial_samples
from knowledge.smart_home_iot import get_smart_home_samples
from knowledge.factual_rigor import get_factual_samples

# Advanced Knowledge Modules (370 samples)
from knowledge.distributed_systems import get_distributed_systems_samples
from knowledge.advanced_dsa import get_advanced_dsa_samples
from knowledge.deep_math_proofs import get_deep_math_samples
from knowledge.security_crypto import get_security_crypto_samples
from knowledge.spoken_tamil_dialogues import get_tamil_dialogues
from knowledge.quantitative_finance import get_quant_finance_samples

WORKSPACE = SCRIPTS_DIR.parent.resolve()
OUTPUT_FILE = WORKSPACE / "data" / "training" / "synthetic_knowledge_dataset.jsonl"

def build_dataset():
    all_samples = []

    print("[*] 1. Synthesizing DSA & LeetCode (Java 21 & Python 3)...")
    all_samples.extend(get_dsa_samples())

    print("[*] 2. Synthesizing Advanced DSA & Hard LeetCode...")
    all_samples.extend(get_advanced_dsa_samples())

    print("[*] 3. Synthesizing Spring Boot 3.5 Architecture...")
    all_samples.extend(get_spring_boot_samples())

    print("[*] 4. Synthesizing Distributed Systems Architecture...")
    all_samples.extend(get_distributed_systems_samples())

    print("[*] 5. Synthesizing Mathematical Proofs with strict <think> tags...")
    all_samples.extend(get_math_samples())

    print("[*] 6. Synthesizing Deep Mathematical Proofs with strict <think> tags...")
    all_samples.extend(get_deep_math_samples())

    print("[*] 7. Synthesizing Security & Cryptography Architecture...")
    all_samples.extend(get_security_crypto_samples())

    print("[*] 8. Synthesizing Modern Spoken Tamil (பாஸ் & Slang)...")
    all_samples.extend(get_tamil_samples())

    print("[*] 9. Synthesizing Day-to-Day Spoken Tamil Dialogues...")
    all_samples.extend(get_tamil_dialogues())

    print("[*] 10. Synthesizing Financial Analysis & Valuation...")
    all_samples.extend(get_financial_samples())

    print("[*] 11. Synthesizing Quantitative Finance & Option Greeks...")
    all_samples.extend(get_quant_finance_samples())

    print("[*] 12. Synthesizing Smart Home IoT & Win32 Automation...")
    all_samples.extend(get_smart_home_samples())

    print("[*] 13. Synthesizing Factual Rigor & General Knowledge...")
    all_samples.extend(get_factual_samples())

    # Validation & Invariant Checking
    print(f"\n[*] Validating {len(all_samples)} synthesized records...")
    categories = Counter()
    for i, sample in enumerate(all_samples):
        assert "category" in sample and sample["category"], f"Sample {i} missing category"
        assert "instruction" in sample and sample["instruction"].strip(), f"Sample {i} missing instruction"
        assert "output" in sample and sample["output"].strip(), f"Sample {i} missing output"
        if sample["category"] == "MATH_REASONING":
            assert sample["output"].startswith("<think>"), f"Math sample {i} missing opening <think> tag"
            assert "</think>" in sample["output"], f"Math sample {i} missing closing </think> tag"
        categories[sample["category"]] += 1

    # Write output JSONL
    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        for s in all_samples:
            f.write(json.dumps(s, ensure_ascii=False) + "\n")

    print("\n" + "=" * 65)
    print(f"[✓] Successfully generated {len(all_samples)} high-precision expert samples!")
    print(f"[✓] Dataset written to: {OUTPUT_FILE}")
    print("=" * 65)
    print("Category Breakdown:")
    for cat, count in categories.most_common():
        print(f"  • {cat:<28}: {count:>4} samples")
    print("=" * 65)

    return len(all_samples)

if __name__ == "__main__":
    build_dataset()
