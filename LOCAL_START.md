# Run JARVIS locally

Prerequisites: JDK 21, Maven, Node.js/npm, and [Ollama](https://ollama.com/) with the configured chat model installed. The default model is `qwen3:1.7b`; run `ollama pull qwen3:1.7b` once. Start Ollama before JARVIS. Optional `.env` values are read without executing the file as shell code.

## Windows

The default model context is 2,048 tokens with up to 384 output tokens and one concurrent generation. These defaults also apply on Linux. To tune them set `JARVIS_CONTEXT_LENGTH` and `JARVIS_OUTPUT_TOKENS` in `.env`, leaving at least 512 tokens for input. Longer histories, file excerpts and replies may be shortened or rejected under the smaller budget.

From the project directory, run `powershell -ExecutionPolicy Bypass -File .\run-local.ps1`. The script installs frontend packages on first use, packages the current backend, starts it as a direct Java process, and runs the UI. Open `http://127.0.0.1:5173`. Press Ctrl+C to stop. Use `-Install` to reinstall packages.

## Linux

From the project directory, run `bash ./run-local.sh`. It installs frontend packages on first use, packages the current backend, starts it as a direct Java process, and runs the UI. Open `http://127.0.0.1:5173`. Press Ctrl+C to stop.

The scripts use `JAVA_HOME/bin/java` when `JAVA_HOME` is set, then check for JDK 21 before building. They wait up to 60 seconds for `http://127.0.0.1:18080/api/v1/health/live` before starting the UI and stop the backend when the UI exits or startup fails. The backend console log is `backend-local.log`; Spring's rotating application log is `logs/jarvis.log`. Both services bind to loopback; the Vite UI proxies `/api` to the backend. A running Ollama service is required for chat. The startup scripts do not delete or replace existing data.

## Verify the packaged app

If another Maven build is active, give verification its own output directory with `mvn -f backend/pom.xml verify "-Djarvis.build.directory=../.tools/check-build"`. Set `JARVIS_TEST_JAR` to the absolute path of the resulting JAR under `.tools/check-build` before the browser check. The default build still uses `backend/target`.

Run these commands from the repository root with JDK 21 and Chrome or Chromium installed. Set `CHROME_BIN` to the browser executable if it is outside the default installation paths.

```sh
npm --prefix frontend ci
npm --prefix frontend test
npm --prefix frontend run build
mvn -f backend/pom.xml verify
npm --prefix frontend run test:local
```

The last check starts the packaged server on a temporary port in a fresh directory with model access disabled. It verifies the composer label, checks for horizontal overflow at 1366 and 390 pixels, runs `desktop status`, and confirms that editing an approved email disables sending. It never presses Send. See [model measurements](docs/LOCAL_CHECKS.md), [dictation setup](docs/LOCAL_SPEECH.md) and [Gmail setup](docs/GMAIL.md).
