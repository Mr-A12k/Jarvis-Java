#!/usr/bin/env bash
set -euo pipefail
project_root="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
for executable in mvn npm; do
  command -v "$executable" >/dev/null || { printf 'Missing %s. Install JDK 21, Maven, and Node.js.\n' "$executable" >&2; exit 1; }
done
if [[ -n "${JAVA_HOME:-}" && -x "$JAVA_HOME/bin/java" ]]; then
  java_exe="$JAVA_HOME/bin/java"
else
  java_exe="$(command -v java || true)"
fi
[[ -n "$java_exe" ]] || { printf 'Missing java. Install JDK 21.\n' >&2; exit 1; }
"$java_exe" -version 2>&1 | grep -q 'version "21\.' || { printf 'JARVIS requires JDK 21.\n' >&2; exit 1; }
# Read supported settings without evaluating .env as shell code.
if [[ -f "$project_root/.env" ]]; then
  while IFS= read -r line; do
    if [[ "$line" =~ ^(JARVIS_[A-Z_]+|OLLAMA_BASE_URL)=(.*)$ ]]; then
      key="${BASH_REMATCH[1]}"; value="${BASH_REMATCH[2]}"
      value="${value%\"}"; value="${value#\"}"
      value="${value%\'}"; value="${value#\'}"
      export "$key=$value"
    fi
  done < "$project_root/.env"
fi
if [[ "${JARVIS_PORT:-18080}" != "18080" ]]; then printf 'The local Vite proxy requires JARVIS_PORT=18080.\n' >&2; exit 1; fi
for size in small tiny; do
  model_file="$project_root/.tools/ggml-$size-q5_1.bin"
  if [[ -z "${JARVIS_WHISPER_MODEL:-}" && -f "$model_file" ]]; then
    export JARVIS_WHISPER_MODEL="$model_file"
  fi
done
if [[ ! -d "$project_root/frontend/node_modules" ]]; then (cd "$project_root/frontend" && npm ci); fi
(cd "$project_root/backend" && mvn -B -ntp package -DskipTests)
backend_jar="$project_root/backend/target/jarvis-backend-0.1.0-SNAPSHOT.jar"
[[ -f "$backend_jar" ]] || { printf 'Backend JAR was not created.\n' >&2; exit 1; }
(cd "$project_root" && exec "$java_exe" -jar "$backend_jar") > "$project_root/backend-local.log" 2> "$project_root/backend-local-error.log" &
backend_pid=$!
cleanup() { kill "$backend_pid" 2>/dev/null || true; wait "$backend_pid" 2>/dev/null || true; }
trap cleanup EXIT INT TERM
health_url='http://127.0.0.1:18080/api/v1/health/live'
ready=0
for _ in {1..60}; do
  kill -0 "$backend_pid" 2>/dev/null || { printf 'Backend exited during startup. See backend-local-error.log.\n' >&2; exit 1; }
  if curl --silent --fail --max-time 2 "$health_url" >/dev/null; then ready=1; break; fi
  sleep 1
done
[[ "$ready" -eq 1 ]] || { printf 'Backend did not become healthy at %s. See backend-local-error.log.\n' "$health_url" >&2; exit 1; }
printf 'Backend: http://127.0.0.1:18080 (backend-local.log)\nUI: http://127.0.0.1:5173\nPress Ctrl+C to stop both.\n'
cd "$project_root/frontend"
npm run dev -- --host 127.0.0.1
