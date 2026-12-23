"""Run a small reproducible offline smoke test. No external requests or saved prompts."""
import json
import time
import urllib.request
import os

model = os.environ.get("JARVIS_CHAT_MODEL", "qwen3:1.7b")
cases = [
    ("Reply with just the result of 17 times 13.", "221"),
    ("What does Python len([3,4,5]) return? Only output the number.", "3"),
    ("Context: The session is in Madurai. Answer only with the city.", "Madurai"),
    ("தமிழில் மட்டும் பதில் சொல்லுங்கள். ஒன்று கூட்டல் ஒன்று எத்தனை? இலக்கத்தில் மட்டும் பதில் தரவும்.", "2"),
]
for prompt, expected in cases:
    request = urllib.request.Request("http://127.0.0.1:11434/api/generate", json.dumps({
        "model":model, "prompt":prompt, "stream":True, "think":False,
        "options":{"temperature":0,"num_ctx":2048,"num_predict":32}
    }).encode(), {"Content-Type":"application/json"})
    start = time.monotonic()
    first = None
    answer = ""
    with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(request, timeout=90) as response:
        for line in response:
            event = json.loads(line)
            answer += event.get("response","")
            if answer and first is None:
                first = time.monotonic()-start
    print(json.dumps(dict(model=model, expected=expected, passed=answer.strip().rstrip(".")==expected,
                          first_seconds=first, total_seconds=time.monotonic()-start)), flush=True)
