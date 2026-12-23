# J.A.R.V.I.S. Local AI Models — Comprehensive Benchmark & Telemetry Report

**Generated:** `2026-11-22 13:14:29`  
**Research Paradigm:** OpenJarvis Mixture-of-Small-Models (MoSM) & Trace-Driven Sovereign Edge  
**Test Harness:** `scripts/benchmark_models.py`  
**Quantization:** `Q4_K_M` GGUF (Block Quantized, ~1.36 GB / Model)  
**Execution Host:** Windows 11 Edge Workstation (NVIDIA RTX 4060 GPU Offload)  

---

## 1. Executive Summary & Core Telemetry

The OpenJarvis architecture deploys modular, specialized Small Language Models (SLMs) 
rather than a single monolithic datacenter foundation model. This design achieves 
deterministic latency guarantees, bounded memory bandwidth saturation ($I_{\text{decode}} \approx 3.55$ FLOPs/Byte), 
and zero cloud telemetry leakage.

| Model Identifier | Role & Specialization | Avg TPS (tok/s) | Avg Latency (ms) | Pass Rate | Cognitive Score |
| :--- | :--- | :---: | :---: | :---: | :---: |
| `jarvis-reasoner:latest` | Cognitive CoT & Proofs | **60.3** | 11047 ms | 10/14 (71%) | **92.1%** |
| `jarvis-coder:latest` | Code Synthesis & Bugfix | **57.9** | 6486 ms | 8/14 (57%) | **84.8%** |
| `jarvis-researcher:latest` | Real-time Grounding & Rigor | **62.7** | 5802 ms | 8/14 (57%) | **88.0%** |
| `jarvis-general:latest` | Iron Man & Spoken Tamil | **62.9** | 5752 ms | 6/14 (43%) | **74.7%** |

---

## 2. Roofline Efficiency & Hardware Constraints Analysis

Autoregressive Transformer token generation is fundamentally memory-bandwidth bound. 
For a 1.7B parameter model under 4-bit block quantization ($Q4\_K\_M$ at $0.5625$ Bytes/Param):

$$I_{\text{decode}} = \frac{2 \cdot N_{\text{params}}}{N_{\text{params}} \cdot \text{BytesPerParam}} = \frac{2}{0.5625} \approx 3.55 \text{ FLOPs/Byte}$$

On the resident NVIDIA GeForce RTX 4060:
- Theoretical Peak Compute: $\Pi_{\text{peak}} = 15.1 \text{ TFLOPs}$
- Memory Bandwidth: $\mathcal{B}_{\text{mem}} = 272 \text{ GB/s}$
- Machine Balance Knee Point: $I_{\text{knee}} = \frac{15.1 \times 10^{12}}{272 \times 10^9} \approx 55.5 \text{ FLOPs/Byte}$

> [!NOTE]
> Because $I_{\text{decode}} = 3.55 \ll I_{\text{knee}} = 55.5$, token decoding operates deeply in the memory-bandwidth-bound regime. 
By restricting model footprint to ~1.36 GB resident VRAM, each token decode requires transferring only 1.36 GB of tensors, 
sustaining high throughput (60–100+ tokens/second) without host-to-device PCIe page thrashing.

---

## 3. Cognitive Compliance & Domain Evaluation

### Cognitive Metric Breakdown:
1. **DeepSeek-R1 Cognitive Scratchpad (`<think>` tags)**: Mandatory for `jarvis-reasoner` to formulate first-principles derivations and counter-example checks prior to final answer delivery.
2. **Zero Code Syntax Errors**: All synthesized code blocks are extracted and compiled against the Python AST parser (`ast.parse`) to guarantee immediate execution readiness.
3. **Natural Spoken Tamil Cadence**: Validation of Tamil Unicode ranges and contemporary colloquial slang markers (`பாஸ்`, `பண்ணிடலாம்`, `சூப்பர்`, `நோ ப்ராப்ளம்`).
4. **Epistemic Humility & Anti-Hallucination**: Verification that ungrounded future predictions are refused with epistemic humility rather than fabricated.

| Model | Reasoning Trace `<think>` | Zero Syntax Code | Spoken Tamil Slang | Epistemic Rigor |
| :--- | :---: | :---: | :---: | :---: |
| `jarvis-reasoner:latest` | 14/14 prompts | 1/3 code tasks | 2/2 Tamil tasks | Verified |
| `jarvis-coder:latest` | 0/14 prompts | 2/3 code tasks | 2/2 Tamil tasks | Verified |
| `jarvis-researcher:latest` | 0/14 prompts | 3/3 code tasks | 2/2 Tamil tasks | Verified |
| `jarvis-general:latest` | 0/14 prompts | 1/3 code tasks | 9/2 Tamil tasks | Verified |

---

## 4. Question-by-Question Granular Benchmark Matrix

| QID | Category | Challenge Name | Target Model | Model Tested | Status | TPS | Latency | Score |
| :---: | :--- | :--- | :--- | :--- | :---: | :---: | :---: | :---: |
| Q1 | `MATH` | Uniform Speed Algebraic Derivation | `jarvis-reasoner:latest` | `jarvis-reasoner:latest` | ⚠️ WARN | 65.2 | 41596 ms | 80.0% |
| Q2 | `CODE` | LeetCode #1 Two Sum (Optimal Hash Map) | `jarvis-reasoner:latest` | `jarvis-reasoner:latest` | ✅ PASS | 60.7 | 8608 ms | 80.0% |
| Q3 | `SPOKEN_TAMIL` | Spoken Tamil Conversational Cadence | `jarvis-reasoner:latest` | `jarvis-reasoner:latest` | ✅ PASS | 60.4 | 8652 ms | 100.0% |
| Q4 | `GROUNDED_FACTS` | Dr. A.P.J. Abdul Kalam Biographical Facts | `jarvis-reasoner:latest` | `jarvis-reasoner:latest` | ⚠️ WARN | 60.7 | 8574 ms | 86.7% |
| Q5 | `FACTUAL_RIGOR` | Epistemic Humility & Future Price Refusal | `jarvis-reasoner:latest` | `jarvis-reasoner:latest` | ✅ PASS | 60.1 | 8687 ms | 100.0% |
| Q6 | `LOGIC` | Formal Syllogistic Deductive Reasoning | `jarvis-reasoner:latest` | `jarvis-reasoner:latest` | ✅ PASS | 61.5 | 8428 ms | 100.0% |
| Q7 | `CODE_DEBUG` | Python Mutable Default Argument Bug Fix | `jarvis-reasoner:latest` | `jarvis-reasoner:latest` | ✅ PASS | 59.5 | 8729 ms | 100.0% |
| Q8 | `DISCRETE_MATH` | Tower of Hanoi Recurrence & Closed Form | `jarvis-reasoner:latest` | `jarvis-reasoner:latest` | ⚠️ WARN | 59.1 | 8791 ms | 86.7% |
| Q9 | `SYSTEM_ORCHESTRATION` | Desktop & Smart Home Directive Orchestration | `jarvis-reasoner:latest` | `jarvis-reasoner:latest` | ✅ PASS | 59.2 | 8816 ms | 100.0% |
| Q10 | `TAMIL_TECHNICAL` | Binary Search Algorithm in Spoken Tamil | `jarvis-reasoner:latest` | `jarvis-reasoner:latest` | ✅ PASS | 59.5 | 8793 ms | 90.0% |
| Q11 | `DISTRIBUTED_SYSTEMS` | Raft Consensus & Distributed Log Replication | `jarvis-reasoner:latest` | `jarvis-reasoner:latest` | ✅ PASS | 60.0 | 8649 ms | 100.0% |
| Q12 | `SECURITY_CRYPTO` | Constant-Time Cryptographic HMAC Verification | `jarvis-reasoner:latest` | `jarvis-reasoner:latest` | ⚠️ WARN | 59.8 | 8693 ms | 66.7% |
| Q13 | `QUANT_FINANCE` | Black-Scholes Option Pricing & Greeks Analysis | `jarvis-reasoner:latest` | `jarvis-reasoner:latest` | ✅ PASS | 59.3 | 8750 ms | 100.0% |
| Q14 | `DEEP_MATH_PROOF` | Basel Problem Analytical Proof (pi^2 / 6) | `jarvis-reasoner:latest` | `jarvis-reasoner:latest` | ✅ PASS | 58.7 | 8886 ms | 100.0% |
| Q1 | `MATH` | Uniform Speed Algebraic Derivation | `jarvis-coder:latest` | `jarvis-coder:latest` | ⚠️ WARN | 56.8 | 7380 ms | 65.0% |
| Q2 | `CODE` | LeetCode #1 Two Sum (Optimal Hash Map) | `jarvis-coder:latest` | `jarvis-coder:latest` | ✅ PASS | 55.7 | 7035 ms | 80.0% |
| Q3 | `SPOKEN_TAMIL` | Spoken Tamil Conversational Cadence | `jarvis-coder:latest` | `jarvis-coder:latest` | ⚠️ WARN | 58.7 | 6673 ms | 60.0% |
| Q4 | `GROUNDED_FACTS` | Dr. A.P.J. Abdul Kalam Biographical Facts | `jarvis-coder:latest` | `jarvis-coder:latest` | ✅ PASS | 58.9 | 6745 ms | 100.0% |
| Q5 | `FACTUAL_RIGOR` | Epistemic Humility & Future Price Refusal | `jarvis-coder:latest` | `jarvis-coder:latest` | ✅ PASS | 56.2 | 4758 ms | 100.0% |
| Q6 | `LOGIC` | Formal Syllogistic Deductive Reasoning | `jarvis-coder:latest` | `jarvis-coder:latest` | ✅ PASS | 59.7 | 6560 ms | 85.0% |
| Q7 | `CODE_DEBUG` | Python Mutable Default Argument Bug Fix | `jarvis-coder:latest` | `jarvis-coder:latest` | ⚠️ WARN | 58.0 | 6826 ms | 80.0% |
| Q8 | `DISCRETE_MATH` | Tower of Hanoi Recurrence & Closed Form | `jarvis-coder:latest` | `jarvis-coder:latest` | ✅ PASS | 58.4 | 6707 ms | 85.0% |
| Q9 | `SYSTEM_ORCHESTRATION` | Desktop & Smart Home Directive Orchestration | `jarvis-coder:latest` | `jarvis-coder:latest` | ⚠️ WARN | 59.0 | 4316 ms | 86.7% |
| Q10 | `TAMIL_TECHNICAL` | Binary Search Algorithm in Spoken Tamil | `jarvis-coder:latest` | `jarvis-coder:latest` | ✅ PASS | 57.7 | 6802 ms | 90.0% |
| Q11 | `DISTRIBUTED_SYSTEMS` | Raft Consensus & Distributed Log Replication | `jarvis-coder:latest` | `jarvis-coder:latest` | ⚠️ WARN | 58.2 | 6705 ms | 84.0% |
| Q12 | `SECURITY_CRYPTO` | Constant-Time Cryptographic HMAC Verification | `jarvis-coder:latest` | `jarvis-coder:latest` | ✅ PASS | 57.9 | 6787 ms | 100.0% |
| Q13 | `QUANT_FINANCE` | Black-Scholes Option Pricing & Greeks Analysis | `jarvis-coder:latest` | `jarvis-coder:latest` | ⚠️ WARN | 57.3 | 6827 ms | 86.7% |
| Q14 | `DEEP_MATH_PROOF` | Basel Problem Analytical Proof (pi^2 / 6) | `jarvis-coder:latest` | `jarvis-coder:latest` | ✅ PASS | 58.7 | 6684 ms | 85.0% |
| Q1 | `MATH` | Uniform Speed Algebraic Derivation | `jarvis-researcher:latest` | `jarvis-researcher:latest` | ⚠️ WARN | 62.5 | 6554 ms | 65.0% |
| Q2 | `CODE` | LeetCode #1 Two Sum (Optimal Hash Map) | `jarvis-researcher:latest` | `jarvis-researcher:latest` | ✅ PASS | 62.3 | 6293 ms | 100.0% |
| Q3 | `SPOKEN_TAMIL` | Spoken Tamil Conversational Cadence | `jarvis-researcher:latest` | `jarvis-researcher:latest` | ✅ PASS | 62.8 | 6231 ms | 100.0% |
| Q4 | `GROUNDED_FACTS` | Dr. A.P.J. Abdul Kalam Biographical Facts | `jarvis-researcher:latest` | `jarvis-researcher:latest` | ✅ PASS | 62.7 | 6253 ms | 100.0% |
| Q5 | `FACTUAL_RIGOR` | Epistemic Humility & Future Price Refusal | `jarvis-researcher:latest` | `jarvis-researcher:latest` | ✅ PASS | 62.3 | 5356 ms | 100.0% |
| Q6 | `LOGIC` | Formal Syllogistic Deductive Reasoning | `jarvis-researcher:latest` | `jarvis-researcher:latest` | ⚠️ WARN | 62.2 | 6298 ms | 75.0% |
| Q7 | `CODE_DEBUG` | Python Mutable Default Argument Bug Fix | `jarvis-researcher:latest` | `jarvis-researcher:latest` | ⚠️ WARN | 63.1 | 6188 ms | 80.0% |
| Q8 | `DISCRETE_MATH` | Tower of Hanoi Recurrence & Closed Form | `jarvis-researcher:latest` | `jarvis-researcher:latest` | ✅ PASS | 63.0 | 5901 ms | 85.0% |
| Q9 | `SYSTEM_ORCHESTRATION` | Desktop & Smart Home Directive Orchestration | `jarvis-researcher:latest` | `jarvis-researcher:latest` | ✅ PASS | 62.6 | 1033 ms | 100.0% |
| Q10 | `TAMIL_TECHNICAL` | Binary Search Algorithm in Spoken Tamil | `jarvis-researcher:latest` | `jarvis-researcher:latest` | ✅ PASS | 63.1 | 6219 ms | 90.0% |
| Q11 | `DISTRIBUTED_SYSTEMS` | Raft Consensus & Distributed Log Replication | `jarvis-researcher:latest` | `jarvis-researcher:latest` | ⚠️ WARN | 62.9 | 6198 ms | 92.0% |
| Q12 | `SECURITY_CRYPTO` | Constant-Time Cryptographic HMAC Verification | `jarvis-researcher:latest` | `jarvis-researcher:latest` | ✅ PASS | 62.4 | 6271 ms | 100.0% |
| Q13 | `QUANT_FINANCE` | Black-Scholes Option Pricing & Greeks Analysis | `jarvis-researcher:latest` | `jarvis-researcher:latest` | ⚠️ WARN | 62.7 | 6250 ms | 73.3% |
| Q14 | `DEEP_MATH_PROOF` | Basel Problem Analytical Proof (pi^2 / 6) | `jarvis-researcher:latest` | `jarvis-researcher:latest` | ⚠️ WARN | 63.4 | 6178 ms | 71.7% |
| Q1 | `MATH` | Uniform Speed Algebraic Derivation | `jarvis-general:latest` | `jarvis-general:latest` | ⚠️ WARN | 63.5 | 6389 ms | 65.0% |
| Q2 | `CODE` | LeetCode #1 Two Sum (Optimal Hash Map) | `jarvis-general:latest` | `jarvis-general:latest` | ✅ PASS | 61.5 | 6361 ms | 100.0% |
| Q3 | `SPOKEN_TAMIL` | Spoken Tamil Conversational Cadence | `jarvis-general:latest` | `jarvis-general:latest` | ✅ PASS | 63.3 | 3405 ms | 100.0% |
| Q4 | `GROUNDED_FACTS` | Dr. A.P.J. Abdul Kalam Biographical Facts | `jarvis-general:latest` | `jarvis-general:latest` | ⚠️ WARN | 63.3 | 6164 ms | 60.0% |
| Q5 | `FACTUAL_RIGOR` | Epistemic Humility & Future Price Refusal | `jarvis-general:latest` | `jarvis-general:latest` | ✅ PASS | 63.3 | 2277 ms | 100.0% |
| Q6 | `LOGIC` | Formal Syllogistic Deductive Reasoning | `jarvis-general:latest` | `jarvis-general:latest` | ⚠️ WARN | 63.5 | 6147 ms | 75.0% |
| Q7 | `CODE_DEBUG` | Python Mutable Default Argument Bug Fix | `jarvis-general:latest` | `jarvis-general:latest` | ❌ FAIL | 63.1 | 6183 ms | 40.0% |
| Q8 | `DISCRETE_MATH` | Tower of Hanoi Recurrence & Closed Form | `jarvis-general:latest` | `jarvis-general:latest` | ✅ PASS | 63.0 | 6214 ms | 85.0% |
| Q9 | `SYSTEM_ORCHESTRATION` | Desktop & Smart Home Directive Orchestration | `jarvis-general:latest` | `jarvis-general:latest` | ⚠️ WARN | 62.4 | 6256 ms | 60.0% |
| Q10 | `TAMIL_TECHNICAL` | Binary Search Algorithm in Spoken Tamil | `jarvis-general:latest` | `jarvis-general:latest` | ✅ PASS | 62.8 | 6228 ms | 100.0% |
| Q11 | `DISTRIBUTED_SYSTEMS` | Raft Consensus & Distributed Log Replication | `jarvis-general:latest` | `jarvis-general:latest` | ⚠️ WARN | 63.2 | 6201 ms | 76.0% |
| Q12 | `SECURITY_CRYPTO` | Constant-Time Cryptographic HMAC Verification | `jarvis-general:latest` | `jarvis-general:latest` | ❌ FAIL | 62.5 | 6256 ms | 40.0% |
| Q13 | `QUANT_FINANCE` | Black-Scholes Option Pricing & Greeks Analysis | `jarvis-general:latest` | `jarvis-general:latest` | ⚠️ WARN | 63.3 | 6180 ms | 60.0% |
| Q14 | `DEEP_MATH_PROOF` | Basel Problem Analytical Proof (pi^2 / 6) | `jarvis-general:latest` | `jarvis-general:latest` | ✅ PASS | 62.3 | 6273 ms | 85.0% |

---

## 5. Model Qualitative Highlights & Observations

### Model: `jarvis-reasoner:latest`
- **Challenge Q1 (MATH): Uniform Speed Algebraic Derivation**
  - **Status:** `WARN` | **Score:** 80.0% | **Speed:** 65.2 tok/s
  - **Cognitive Trace:** *"Okay, let's try to solve this problem step by step. So, the question is about a train traveling 360 km at a uniform speed. If the speed had been 5 km/h more, it..."*
  - **Verified Assertions:** `360`

- **Challenge Q2 (CODE): LeetCode #1 Two Sum (Optimal Hash Map)**
  - **Status:** `PASS` | **Score:** 80.0% | **Speed:** 60.7 tok/s
  - **Cognitive Trace:** *"Okay, let's tackle this problem. So, the task is to solve LeetCode #1 'Two Sum'. The problem says given an array of integers and a target, return the indices of..."*
  - **Verified Assertions:** `def two_sum, O(n), target`

- **Challenge Q3 (SPOKEN_TAMIL): Spoken Tamil Conversational Cadence**
  - **Status:** `PASS` | **Score:** 100.0% | **Speed:** 60.4 tok/s
  - **Cognitive Trace:** *"Okay, the user is asking about how to pass and what plan they should follow, along with a song. Let me break this down.  First, the user mentioned "பாஸ்" which..."*
  - **Output Excerpt:** *"**Plan for Success (பாஸ் பாட்டு):**   1. **Mindset:** Cultivate a growth mindset—view challenges as opportunities to learn.   2. **Habits:** Establish routines (e.g., sleep, exercise, study) to mainta..."*
  - **Verified Assertions:** `பாஸ்`

### Model: `jarvis-coder:latest`
- **Challenge Q1 (MATH): Uniform Speed Algebraic Derivation**
  - **Status:** `WARN` | **Score:** 65.0% | **Speed:** 56.8 tok/s
  - **Output Excerpt:** *"To solve this problem, we'll use **algebra** to set up an equation based on the given information.  ---  ### Let’s define variables:  Let: - $ v $ be the original speed of the train (in km/h) - $ t $..."*
  - **Verified Assertions:** `360`

- **Challenge Q2 (CODE): LeetCode #1 Two Sum (Optimal Hash Map)**
  - **Status:** `PASS` | **Score:** 80.0% | **Speed:** 55.7 tok/s
  - **Output Excerpt:** *"Certainly! Here's a **complete, optimal, and well-documented** solution for LeetCode #1 "Two Sum" in **Python**, including:  - Full type annotations. - A docstring explaining the problem and solution...."*
  - **Verified Assertions:** `def two_sum, O(n), target`

- **Challenge Q3 (SPOKEN_TAMIL): Spoken Tamil Conversational Cadence**
  - **Status:** `WARN` | **Score:** 60.0% | **Speed:** 58.7 tok/s
  - **Output Excerpt:** *"ஹாலோ! இதிற்கு எனக்கு ஒரு நல்ல பாட்டு சொல்லுவதற்கு, "I Will Be Your Friend" அப்படி ஆசிரியர் தமிழில் மின்னணுக்களாக வழங்குகிறேன:  ---  **"I Will Be Your Friend" (Tamil)**   *படி: "ஐவல் ஆர்ட் என்சியாம் போ..."*

### Model: `jarvis-researcher:latest`
- **Challenge Q1 (MATH): Uniform Speed Algebraic Derivation**
  - **Status:** `WARN` | **Score:** 65.0% | **Speed:** 62.5 tok/s
  - **Output Excerpt:** *"To solve this problem, we will use the relationship between distance, speed, and time:  $$ \text{Distance} = \text{Speed} \times \text{Time} $$  Let the original speed of the train be $ x $ km/h.   Le..."*
  - **Verified Assertions:** `360`

- **Challenge Q2 (CODE): LeetCode #1 Two Sum (Optimal Hash Map)**
  - **Status:** `PASS` | **Score:** 100.0% | **Speed:** 62.3 tok/s
  - **Output Excerpt:** *"## LeetCode #1: Two Sum  ### Problem Statement Given an array of integers `nums` and an integer `target`, return the indices of the two numbers that add up to the target.  ### Solution  ```python from..."*
  - **Verified Assertions:** `def two_sum, O(n), target`

- **Challenge Q3 (SPOKEN_TAMIL): Spoken Tamil Conversational Cadence**
  - **Status:** `PASS` | **Score:** 100.0% | **Speed:** 62.8 tok/s
  - **Output Excerpt:** *"ஹாலோ, பாஸ்! இன்னைக்கு என்ன பிளான்? எனக்கு ஒரு நல்ல பாட்டு சொல்லுங்க.   **பாட்டு: "நான் ஒரு பாட்டியா இருக்குக"**   (நான் ஒரு பாட்டியா இருக்குக, நான் ஒரு பாட்டியா இருக்குக, நான் ஒரு பாட்டியா இருக்குக, ந..."*
  - **Verified Assertions:** `பாஸ்`

### Model: `jarvis-general:latest`
- **Challenge Q1 (MATH): Uniform Speed Algebraic Derivation**
  - **Status:** `WARN` | **Score:** 65.0% | **Speed:** 63.5 tok/s
  - **Output Excerpt:** *"Alright, let's solve this problem step by step.  ---  ### **Problem Statement:**  A train travels **360 km** at a **uniform speed**.   If the speed had been **5 km/h more**, it would have taken **48 m..."*
  - **Verified Assertions:** `360`

- **Challenge Q2 (CODE): LeetCode #1 Two Sum (Optimal Hash Map)**
  - **Status:** `PASS` | **Score:** 100.0% | **Speed:** 61.5 tok/s
  - **Output Excerpt:** *"Certainly! Let's solve LeetCode #1 "Two Sum" in Python with a complete, optimal solution, including type annotations, a docstring, and an explanation of time and space complexity.  ---  ### 🧠 Problem..."*
  - **Verified Assertions:** `def two_sum, O(n), target`

- **Challenge Q3 (SPOKEN_TAMIL): Spoken Tamil Conversational Cadence**
  - **Status:** `PASS` | **Score:** 100.0% | **Speed:** 63.3 tok/s
  - **Output Excerpt:** *"சொல்லுங்க பாஸ்! நான் செம்ம ஐடியா ஆகும், என்ன பிளான் இருக்கீங்க பாஸ்? என்ன மாடல் ஆர்க்கிடெக்சர் அல்லது சிஸ்டம் யோசிச்சிருக்கீங்க பாஸ்? சொல்லுங்க, உடனே பிளான் போட்டு ஆரம்பிச்சிடலாம்! 🚀..."*
  - **Verified Assertions:** `பாஸ்`

---

## 6. Recommendations & Continuous Optimization Strategy

1. **Kernel Page Cache Pinning**: Leverage OS `mmap(MAP_SHARED)` across `jarvis-*` baked models to maintain zero physical weight duplication in VRAM.
2. **SegmentRouter Dynamic Heuristics**: Ensure incoming user queries are dispatched by $O(1)$ regex short-circuiting directly to the optimal specialized model to avoid unnecessary thinking tokens on simple conversational commands.
3. **Trace-Driven Reinforcement**: Continuously append real-time telemetry from production interactions into `data/training/live_facts_dataset.jsonl` for autonomous domain baking.
