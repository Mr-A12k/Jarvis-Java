# Local model checks

Run python -X utf8 scripts/check_local_model.py with Ollama running. Set JARVIS_CHAT_MODEL in the shell to compare another installed model. This run used qwen3:1.7b, temperature zero, thinking disabled, a 2,048 token context and 32 output tokens. Ollama reported 5.9 GiB system memory and an RTX 2050 with 4 GiB VRAM. Times are seconds from the client.

| Probe | Exact match | First output | Total |
| --- | --- | ---: | ---: |
| Arithmetic including cold load | Yes | 55.727 | 55.834 |
| Python list length | Yes | 0.694 | 0.729 |
| Context lookup | Yes | 0.691 | 0.755 |
| Tamil arithmetic with a digit answer | No | 0.562 | 1.049 |

These four checks cannot establish overall accuracy. The base model missed the Tamil arithmetic probe. JARVIS now handles supported arithmetic before model inference. The packaged browser returned 2 for `ஒன்று கூட்டல் ஒன்று எத்தனை?`, 12 for `What is seven plus five?` and 5 for `ஏழு minus இரண்டு` with Ollama unavailable. These are application results, independent of model quality.

## Synthetic speech checks on Windows

On 20 December 2026 the checks used eSpeak NG audio converted to 16 kHz mono WAV and whisper.cpp b5907 on CPU. The table covers two utterances, each decoded in its specified language. Wording varies between direct WAV and browser capture because Chrome records and re-encodes the synthetic input.

| Reference | Tiny Q5 direct | Small Q5 via Chrome before tuning |
| --- | --- | --- |
| What is seven plus five? | What in seven plus five? | What is 7 + 5? |
| ஒன்று கூட்டல் ஒன்று எத்தனை? | அம்று கூட்டாக அம்று எட்டாயில் | ஒன்றுக்குத் தல் ஒன்றுக்குத் தனாய் |

In a direct WAV trial, the short English configuration returned `What is 7 + 5?` in 3.95 seconds. Smaller audio windows of 384, 512 and 768 tokens did not fix the Tamil transcript. The Tamil vocabulary prompt produced question marks on this Windows runtime and was discarded. These timings include process launch and depend on system load. No microphone recording from the user was used. A representative real-speech corpus is needed to measure accent accuracy. See [speech benchmarking](LOCAL_SPEECH.md).

## Windows integration checks

On 20 December 2026 the isolated Maven verification run passed 371 tests and skipped three opt-in checks. The three checks passed in separate runs using a disposable PostgreSQL database, local retrieval with four distractor questions, and live general chat. General chat failed to allocate model memory with the earlier 8,192-token default under load. The final 2,048-token context and 384-token output cap passed the general chat probe in 30.213 seconds. Available system memory varied between runs.

Live quote checks retrieved NIFTY 50, Sensex, S&P 500 and Nasdaq Composite with timestamps. The HTTP search provider returned a human-verification page. The official documentation lookup passed through the publisher catalog. Arbitrary public search still depends on provider availability. Gmail OAuth and message submission were exercised against a loopback test server. No Google account was connected or message delivered.

The UI suite passed 39 tests. Chrome used simulated audio and verified an editable transcript, saving a correction, executing the corrected arithmetic command and revoking approval when the email changed. The speech scoring suite passed five Python tests. Linux launcher syntax was checked on Windows. Native Linux window-manager behavior and physical microphone accuracy were not measured.

The direct model probes above bypass the application's router. The router prefers installed specialist models and uses the configured chat model as a fallback. On this machine the separate live chat test selected `jarvis-general:latest` and returned the requested word in 31.007 seconds. The live search test obtained HTTPS sources for PostgreSQL documentation. It did not test financial quotes.

To repeat these two checks in PowerShell with Ollama running and internet access, use a fresh terminal from the project root.

```powershell
$env:JARVIS_LIVE_TEST = 'true'
$env:JARVIS_WEB_TEST = 'true'
$env:JARVIS_TEST_LOCAL_RESEARCH = 'true'
$env:JARVIS_TEST_OLLAMA_PORT = '11434'
mvn.cmd -f backend/pom.xml test "-Dtest=LiveOllamaTest,LiveWebSearchTest,LocalResearchIntegrationTest"
```

For the separate Windows database check, install PostgreSQL 18 in its default location and run `powershell -ExecutionPolicy Bypass -File .\scripts\test-database.ps1 -Backend`. The script creates a new cluster under `.tools`, uses loopback port 15432, tests rollback and persistence, and stops the cluster. Its data directory remains for diagnosis.

The research check uses a fixed five-document corpus with distractors and four questions. It talks only to local Ollama. If the test port is omitted it uses 11449 for an isolated instance. On a memory-constrained PC run inference, browser and database checks sequentially. A JVM native allocation failure can result from exhausted Windows commit space even if a Java heap limit is set.
