# Local English and Tamil dictation

Open **Tools** beside the composer and choose the dictation language. For short Tamil prompts choose **தமிழ்**. Use **English** for English commands or **Auto** when unsure. Auto detects a primary language and can still miss code switches. The choice stays in browser storage. Dictation stops after 60 seconds. Review and correct the draft before pressing Enter.

## Personal corrections

Start with an empty composer and dictate a short phrase. After editing it, choose **Remember correction on this device** only if you want this browser to retain the original and replacement as plain text. Avoid saving sensitive phrases. The browser stores up to 30 pairs of at most 200 characters each. Older entries are evicted first.

On a later exact match in the same language mode, JARVIS shows the original and offers the replacement. You must select the suggestion and submit it yourself. The match accounts for Unicode composition and extra whitespace. It does not perform fuzzy matching or train the model. Use **Tools → Clear saved dictation corrections** to remove the pairs for this browser origin.

## Local model installation

With Python 3.9 or newer, run `python scripts/fetch_speech_model.py small` from the project root. The downloader resumes missing chunks from Hugging Face and checks the assembled file against a pinned SHA-256 digest before installation. Use `tiny` for a smaller comparison model. Both launchers prefer the verified small filename in `.tools` when no model is configured. The Windows launcher also discovers `.tools/whisper-b5907/Release/whisper-cli.exe`. For other versions set the executable explicitly. On Linux install whisper.cpp and put `whisper-cli` on PATH. The model and executable are separate downloads and excluded from source control.

After launch, check `/api/v1/speech/status` on the local backend. This checks the files are present, while a successful transcription verifies runtime compatibility. The backend permits one decoder at a time to contain memory use.

The composer’s **Dictate** button records in the browser, converts the clip to mono 16 kHz PCM WAV, sends raw WAV bytes only to the local JARVIS backend, and inserts the transcript into the editable draft. Click it again to finish recording; while transcription is running, click **Cancel** to discard the result. The separate **Voice** control keeps its existing conversational behavior.

This feature uses `whisper.cpp` when configured and stays unavailable otherwise. Install/build whisper.cpp and download a multilingual model (for example `ggml-small.bin`), then start the backend with:

```powershell
$env:JARVIS_WHISPER_CPP = 'C:\path\to\whisper-cli.exe'
$env:JARVIS_WHISPER_MODEL = 'C:\path\to\ggml-small.bin'
```

The default executable name is `whisper-cli`; `JARVIS_WHISPER_CPP` overrides it. `JARVIS_WHISPER_MODEL` is required. WAV uploads are capped at 10 MB and execution at three minutes. The `language` query parameter accepts `auto` (default), `en`, or `ta`; set a language explicitly when a short clip or mixed English/Tamil speech is detected incorrectly. Use a multilingual Whisper model for Tamil. English-only models cannot transcribe Tamil. No cloud service is used.

For example, dictate with Tamil forced by calling `POST /api/v1/speech/transcribe?language=ta` and sending a `audio/wav` body. Unknown language codes return HTTP 400. If the process cannot start, the backend returns HTTP 503 with a configuration hint.

## Decoder settings

Browser dictation accepts mono 16-bit PCM at 16 kHz. The server checks WAV chunk boundaries and skips clips with fewer than 160 samples above a low amplitude threshold. This suppresses silence and isolated clicks. It cannot distinguish all background noise from speech. Short English clips up to six seconds using `ggml-small-q5_1.bin` use `-ac 384 -bs 3 -nf`. Tamil, automatic language selection, longer recordings and other models retain the full decoder defaults.

If the short English decoder exits unsuccessfully or returns no text, the backend retries once with the standard settings within the same 175-second deadline. A retry logs the exit code and decoder mode only.

## Browser test with synthetic audio

After packaging, run the following from the project root. Use a short test WAV of approximately three seconds. Chrome uses a simulated microphone. The test prints the transcript and submits a separate controlled correction for arithmetic. No raw transcript is executed. The test never sends mail.

```powershell
$env:JARVIS_WHISPER_CPP = (Resolve-Path .tools/whisper-b5907/Release/whisper-cli.exe).Path
$env:JARVIS_WHISPER_MODEL = (Resolve-Path .tools/ggml-small-q5_1.bin).Path
$env:JARVIS_TEST_LANGUAGE = 'ta'
$env:JARVIS_TEST_WAV = (Resolve-Path .tools/ta-16.wav).Path
npm.cmd --prefix frontend run test:local
```

Use `en` and an English test WAV for English. The local fixtures are ignored by Git. For a fresh checkout, substitute a WAV you have permission to use.

## Reproducible benchmark

Prepare a directory of `.wav`, `.webm`, or other whisper.cpp-supported clips and a matching UTF-8 reference file for each clip, named `clip.ext.txt` (for example `sample.wav.txt`). Keep the corpus fixed when comparing model/build changes. Run:

```powershell
python scripts/benchmark_speech.py --binary C:\path\to\whisper-cli.exe --model C:\path\to\ggml-small.bin --corpus .\speech-corpus
```

The script prints each clip’s wall-clock time and word error rate (case/punctuation insensitive), then total wall time and corpus WER. Pass `--language en` or `--language ta` to force the decoder for the whole corpus; `auto` is the default. Use separate English, Tamil, and code-switched clips when comparing language behavior. The reference should use the transcript’s intended script (Tamil in Tamil script, English in Latin script). It does not modify corpus files.

Run the scorer’s Unicode and silence regression tests with:

```powershell
python -m unittest discover -s scripts -p 'test_benchmark_speech.py' -v
```
