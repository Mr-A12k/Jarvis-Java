# How to Run JARVIS AI & Autonomous Coding Studio

For direct Java, npm, Ollama, PostgreSQL and Python commands, see [Run each component manually](MANUAL_RUN.md).

This guide provides the complete, tested instructions to run the JARVIS AI workspace, autonomous coding agent, neural knowledge graph, desktop application, and the Personal Media Studio AI on Windows.

> **💡 Note**: For the master comprehensive operational manual covering all AI models, GPU offload settings, and deep troubleshooting, see:
> - 📖 **[RUNNING_JARVIS.md](file:///d:/Jarvis/jarvis-ai/RUNNING_JARVIS.md)** (Master System Manual)
> - 🎨 **[MEDIA_STUDIO_GUIDE.md](file:///d:/Jarvis/jarvis-ai/MEDIA_STUDIO_GUIDE.md)** (Photo, Video & Voice Generation Guide)

---

## ⚡ Quick Start: Master Launchers

You can run JARVIS in **Full System mode**, **Web mode**, **Desktop App mode**, or run the **Media Studio AI Engine** separately.

### 1. Full System Mode (Recommended: Web UI + Media Studio GPU Engine)
Double-click `start-all.bat` in the project root (`D:\Jarvis\jarvis-ai\start-all.bat`), or run:
```cmd
start-all.bat
```
* **PowerShell**: `powershell -File scripts/start-all.ps1`
* **What happens**: Spawns the Media Studio GPU engine (Port `18089`) in the background, starts the Spring Boot backend on port `18080`, and opens [http://127.0.0.1:18080](http://127.0.0.1:18080) in your browser. Gives you full access to AI Chat, Coding Agent, Knowledge Graph, Photo Generation, Video Animation, and Voice Cloning.

---

### 2. Web Mode Only (Default Browser)
Double-click `start-web.bat` in the project root (`D:\Jarvis\jarvis-ai\start-web.bat`), or run:
```cmd
start-web.bat
```
* **PowerShell**: `powershell -File scripts/start-web.ps1`
* **What happens**: Starts the JARVIS backend on port `18080` (if not already running) and opens [http://127.0.0.1:18080](http://127.0.0.1:18080) in your default web browser.

---

### 3. Desktop Application Mode (Standalone Studio)
Double-click `start-coding-app.bat` in the project root (`D:\Jarvis\jarvis-ai\start-coding-app.bat`), or run:
```cmd
start-coding-app.bat
```
* **PowerShell**: `powershell -File scripts/start-desktop-app.ps1 -View coding`
* **What happens**: Starts the JARVIS backend on port `18080` (if not already running) and opens a dedicated, borderless Chromium app window (Microsoft Edge / Chrome) with an isolated user profile (`data/desktop-coding-profile`). This prevents background tab throttling during multi-hour autonomous coding tasks.

---

### 4. Personal Media Studio AI Engine Only (Photo / Video / Voice)
Double-click `start-media-studio.bat` in the project root (`D:\Jarvis\jarvis-ai\start-media-studio.bat`), or run:
```cmd
start-media-studio.bat
```
* **PowerShell**: `powershell -File scripts/start-media-studio.ps1`
* **What happens**: Activates the isolated Python 3.11 GPU virtual environment (`.venv-media`) with PyTorch CUDA 12.4 and starts the Media Studio server on port `18089`.

---

### 5. Interactive Master Launcher (`start.bat`)
Double-click `start.bat` for an interactive menu with a 5-second automatic fallback:
```cmd
start.bat
```
Menu options:
- `[1]` Full System: Web UI + Media Studio Engine (Recommended)
- `[2]` Web Browser Mode (Backend + Web UI on Port 18080)
- `[3]` Desktop Studio App (Standalone Chromium Window)
- `[4]` Media Studio AI Engine Only (Photo/Video/Voice on Port 18089)
- `[5]` Backend Console Server Only
- `[6]` All Components (Web + Desktop App + Media Studio Engine)

---

## ❓ Why Couldn't Web and App Run Separately Before?

If you tried running both earlier and encountered issues, here is the technical root cause and how it was resolved:

| Previous Limitation | Root Cause | Fix Applied |
| :--- | :--- | :--- |
| **Running one killed the other** | The startup scripts previously ran `Get-NetTCPConnection -LocalPort 18080 \| Stop-Process -Force` unconditionally on every launch. Starting Web killed the App backend, and starting App killed the Web backend. | Scripts now check if the backend is already running on the port. If alive, the new launcher **safely reuses the shared backend** without terminating it. |
| **Hardcoded Port 18080** | Both launchers were hardcoded to port `18080` without dynamic port parameters. | Scripts now accept `-Port <number>` (`18080`, `18082`, etc.) and set `$env:JARVIS_PORT` dynamically. |
| **No Dedicated Web Launcher** | `start.bat` only launched the backend console and blocked with `pause`, without opening the browser. | Added `start-web.bat` and `scripts/start-web.ps1` which automatically perform health checks and launch your browser. |
| **Profile Conflicts in Browser** | Launching multiple Chromium app instances without an isolated profile attached to the existing browser session. | Desktop studio uses `--user-data-dir=data/desktop-coding-profile` so it runs in complete isolation from regular browsing. |

---

## 🚀 Advanced Execution Modes

### Mode A: Concurrent Run (Shared Backend on Port 18080)
Both Web and Desktop App share the same local database, vector store, and Ollama connection:
1. Double-click `start-web.bat` (opens browser at `http://127.0.0.1:18080`).
2. Double-click `start-coding-app.bat` (opens standalone studio window).
3. Both run concurrently without any conflict.

### Mode B: Fully Isolated Ports (Independent Backends)
If you want two completely independent backend instances:
1. **Web Instance (Port 18080)**:
   ```cmd
   start-web.bat -Port 18080
   ```
2. **Desktop App Instance (Port 18082)**:
   ```cmd
   start-coding-app.bat -Port 18082
   ```

### Mode C: Developer Mode (Vite Hot-Reload)
When actively editing frontend React code in `frontend/src/`:
1. **Terminal 1 (Backend API)**:
   ```powershell
   powershell -File scripts/start-backend.ps1
   ```
2. **Terminal 2 (Vite Dev Server)**:
   ```powershell
   cd frontend
   npm run dev
   ```
* Access frontend with hot-reload at [http://localhost:5173](http://localhost:5173) (API requests proxy to port `18080`).

---

## 📋 Complete Step-by-Step Setup

### Step 1: Prerequisites
1. **Java 21**:
   ```powershell
   & 'D:\Tools\jdk-21\bin\java.exe' -version
   ```
2. **Ollama Service & Models**:
   Ensure Ollama is running (`11434`) with the recommended lightweight models:
   ```powershell
   ollama pull qwen3:1.7b
   ollama pull all-minilm:22m
   ```
   *(For coding agent: `ollama pull qwen2.5-coder:1.5b` or `deepseek-r1:1.5b`)*

### Step 2: Build & Package (If Code Was Modified)
```powershell
# Build frontend bundle:
cd frontend
npm run build
cd ..

# Package unified backend JAR:
cd backend
mvn.cmd package -DskipTests
cd ..
```

### Step 3: Run Automated Tests
```powershell
# Backend tests (312 passed):
powershell -File scripts/test-backend.ps1

# Frontend tests (33 passed):
cd frontend
npm test -- --run
cd ..
```

### Step 4: Media Studio AI Engine Verification
```powershell
# Run Media Studio health & zero-leak audit:
& 'd:\Jarvis\jarvis-ai\.venv-media\Scripts\python.exe' scripts/test_media_studio.py

# Run Media Studio Spring Boot integration tests:
cd backend
mvn.cmd test -Dtest=MediaStudioTest
cd ..
```
*(For complete technical details, see [RUNNING_JARVIS.md](file:///d:/Jarvis/jarvis-ai/RUNNING_JARVIS.md) and [MEDIA_STUDIO_GUIDE.md](file:///d:/Jarvis/jarvis-ai/MEDIA_STUDIO_GUIDE.md))*
```
