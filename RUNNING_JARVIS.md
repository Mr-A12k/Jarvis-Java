# JARVIS AI — Complete System Operation & Run Guide
### Sovereign Local AI Assistant, Autonomous Coding Studio & Personal Media Studio
**Hardware Profile**: NVIDIA GeForce RTX 2050 (4GB VRAM) • AMD Ryzen 5 5500H • 8GB RAM • Drive C NVMe SSD

---

## ⚡ Quick Start: 1-Click Launch Options

JARVIS AI is pre-configured with Windows batch scripts for every workflow. All scripts reside in the project root (`D:\Jarvis\jarvis-ai`).

| Launcher Script | What It Starts | Ideal Use Case |
| :--- | :--- | :--- |
| **`start.bat`** | **Master Interactive Menu** (5-sec default fallback) | General daily usage with full control over launch mode |
| **`start-all.bat`** | **Full System**: Backend (18080) + Media Studio GPU Engine (18089) + Web UI | Recommended for full creative & AI assistant capabilities |
| **`start-web.bat`** | **Web Mode**: Spring Boot Backend (18080) + Default Web Browser | Chat, Coding, RAG documents, Knowledge Graph |
| **`start-coding-app.bat`** | **Desktop Studio**: Backend (18080) + Standalone Borderless Chromium Window | Heavy, multi-hour autonomous coding without browser tab throttling |
| **`start-media-studio.bat`** | **Media Studio Engine**: FastAPI PyTorch GPU Server (18089) | Dedicated AI Photo, Image-to-Video & Voice generation engine |

---

## 🖥️ System Architecture & Port Allocation

```
+-----------------------------------------------------------------------------------------+
|                                    JARVIS AI WORKSPACE                                  |
|                                                                                         |
|  [React 19 Frontend]             [Spring Boot Backend]             [Media Studio Engine] |
|   Web: http://127.0.0.1:18080 <-> Java 21 (Port 18080)        <-> FastAPI (Port 18089)   |
|   Dev: http://localhost:5173      • REST API & WebSocket Proxy     • PyTorch 2.6+cu124   |
|   Desktop: Isolated App Window    • AiToolRegistry (Tool Gating)   • RTX 2050 CUDA Offload|
|                                   • Directory Traversal Protection • Bundled FFmpeg      |
+-----------------------------------------------------------------------------------------+
                                          |
                +-------------------------+-------------------------+
                |                                                   |
      [Local Ollama LLM]                                  [Drive C NVMe SSD Cache]
       Port 11434 (Host RAM)                              C:\Users\Kabil\.cache\jarvis_studio
       • qwen3:1.7b (Chat & Reasoning)                    • epiCRealism SD1.5 (~2.2 GB VRAM)
       • qwen2.5-coder:1.5b (Coding Studio)               • AnimateLCM I2V (~3.4 GB VRAM)
       • all-minilm:22m (Semantic Embeddings)             • F5-TTS Zero-Shot (~1.6 GB VRAM)
```

### Active Port Reference

| Service | Port | Description |
| :--- | :--- | :--- |
| **JARVIS Core Backend** | `18080` | Spring Boot 3.5.x, Java 21, REST endpoints, static frontend host |
| **Personal Media Studio** | `18089` | Python 3.11 FastAPI server for photo, video, voice cloning, and audio-video muxing |
| **Ollama Local LLM** | `11434` | Local model inference (`qwen3:1.7b`, `all-minilm:22m`, `qwen2.5-coder:1.5b`) |
| **Vite Dev Server** | `5173` | *(Developer mode only)* React 19 hot-reloading development server |

---

## 🛡️ Laptop Hardware Safeguards (RTX 2050 / 8GB RAM)

Running modern generative AI models on a laptop with **4 GB VRAM** and **8 GB Host RAM** requires rigorous safety constraints:

1. **Drive C NVMe SSD Layer-Offloading & Memory-Mapping (`mmap`)**:
   - Model weights are stored on Drive C SSD (`C:\Users\Kabil\.cache\jarvis_studio`).
   - Weights are memory-mapped into GPU VRAM on-demand, preventing host DDR4 RAM thrashing and avoiding OS page freezes.
2. **Zero Idle Performance Impact**:
   - When idle, the Python Media Studio engine consumes **0.0 MB VRAM** and **0% CPU**.
   - After each generation job, the pipeline triggers explicit garbage collection and clears CUDA cache:
     ```python
     del pipeline
     gc.collect()
     torch.cuda.empty_cache()
     ```
3. **Sequential GPU Execution Lock (`threading.Lock`)**:
   - The GPU never runs two generative models simultaneously. Photo, Video, and Voice generation requests are queued sequentially to guarantee peak VRAM remains under **3.5 GB** at all times.

---

## 🎨 Creative & Assistant Features: Step-by-Step Usage

### 1. Personal Media Studio (Photo, Video, Voice & Compose)

Access the studio by clicking the **Clapperboard icon** (`Media Studio`) in the left navigation sidebar.

#### A. AI Photo Generation (Text-to-Image)
- **Model**: `epiCRealism / SD 1.5` (860M parameters, FP16).
- **Speed**: **4 to 8 seconds** on RTX 2050 (~2.2 GB VRAM peak).
- **Instructions**:
  1. Open the **Photo** tab.
  2. Enter a prompt (e.g., *"futuristic cyberpunk cityscape in heavy rain, neon reflections, 8k resolution, cinematic lighting"*).
  3. *(Optional)* Expand **Negative Prompt** to suppress artifacts (e.g., *"blurry, low quality, distorted, extra limbs"*).
  4. Choose resolution: **512x512** (recommended for 4GB VRAM) or **768x768**.
  5. Select inference steps: **Fast (15)** (~4s), **Balanced (25)** (~7s), or **Quality (40)** (~11s).
  6. Click **Generate Photo**.
  7. Preview the output, download PNG, or click **"Animate into Video"** to send it directly into the Video animator!

#### B. Image-to-Video Animation (I2V) & Text-to-Video
- **Model**: `AnimateDiff + LCM Motion Adapter` (860M parameters).
- **Speed**: **45 to 90 seconds** per 16-frame motion clip (~3.4 GB VRAM peak with tiled VAE).
- **Instructions**:
  1. Open the **Video** tab.
  2. **Image-to-Video**: Drag and drop any image into the dropzone (or use the one sent from the Photo tab).
  3. **Text-to-Video**: Leave the image box empty to generate motion directly from pure text.
  4. Enter a **Motion Prompt** (e.g., *"slow drone flyover, camera zooms forward, flickering neon lights"*).
  5. Configure frames (16 frames at 8 FPS = 2.0s duration) and steps (**Fast 12**, **Standard 20**, or **Smooth 28**).
  6. Click **Generate Video**. The live progress bar tracks conditioning, motion diffusion, and MP4 encoding.
  7. Preview the video in the looped player and download the MP4.

#### C. Zero-Shot Voice Generation & Voice Cloning
- **Model**: `F5-TTS` (385M parameters, state-of-the-art flow matching voice cloning).
- **Speed**: **2 to 5 seconds** (~1.6 GB VRAM peak).
- **Instructions**:
  1. Open the **Voice** tab.
  2. **Upload Reference Sample**: Drag and drop a **3 to 10 second audio clip** of any voice (`.wav`, `.mp3`, `.ogg`, `.m4a`).
  3. **Reference Transcript** *(Optional)*: Enter what the speaker says in the sample audio (enhances phonetic alignment).
  4. **Target Speech**: Enter the text you want the voice to speak.
  5. Click **Generate Speech**.
  6. Listen in the waveform player and download the generated WAV file.

#### D. Video + Voice Synchronized Composition (FFmpeg)
- **Engine**: Bundled high-performance Libx264 + AAC audio muxer (zero external setup required).
- **Speed**: **< 1 second** (lossless stream copy).
- **Instructions**:
  1. Open the **Compose** tab.
  2. Select your generated video from the dropdown.
  3. Select your cloned audio from the dropdown.
  4. Click **Merge Video + Voice**.
  5. Watch the combined video with matching cloned voice audio in the player and download the final MP4.

#### E. Direct Voice & Chat Tool Integration
You can ask JARVIS directly in natural language from the main AI Chat:
- *"Jarvis, generate a photo of a neon-lit cybernetic samurai standing on a rooftop in Tokyo."*
- *"Jarvis, animate this picture with rain falling and cars speeding past."*
- *"Jarvis, clone this voice sample and speak: Systems are nominal. Ready for deployment."*

---

### 2. Autonomous Coding Studio

Access by clicking the **Code icon** (`Autonomous Coding`) in the left navigation sidebar.

- **Purpose**: Autonomous software development agent capable of reading project structures, analyzing code, editing files, running build tools, and fixing errors automatically.
- **Run in Isolated Window**: Run `start-coding-app.bat` to launch in a standalone borderless Chromium app window with an isolated profile (`data/desktop-coding-profile`). This prevents background tab throttling during long multi-hour tasks.
- **Key Capabilities**:
  - Live workspace tree navigation.
  - Interactive multi-tab terminal execution.
  - Multi-file diff viewer and editor.
  - Autonomous task execution loop with plan review and step confirmation.

---

### 3. Neural Knowledge Graph & Semantic RAG

Access via the **Graph icon** (`Knowledge Graph`) or **Upload Documents** in the chat bar.

- **Document Ingestion**: Upload PDF, DOCX, XLSX, or PPTX files. Text is automatically chunked, embedded using `all-minilm:22m`, and stored in the local vector index.
- **Knowledge Visualization**: 3D/2D interactive graph showing relationships between entities, concepts, and chat history.
- **Cryptographic Security**: Dangerous system operations require explicit user confirmation through a 5-minute time-to-live approval gate.

---

## 📋 Complete Prerequisites & Environment Setup

If setting up on a fresh machine or after moving the workspace, verify the following prerequisites:

### 1. Java 21 JDK
- Pre-installed at `D:\Tools\jdk-21\bin\java.exe`.
- Verify:
  ```powershell
  & 'D:\Tools\jdk-21\bin\java.exe' -version
  ```
  *(Output should report `openjdk version "21.x.x"`)*

### 2. Python 3.11 GPU Virtual Environment (`.venv-media`)
- Pre-configured at `D:\Jarvis\jarvis-ai\.venv-media`.
- Contains: `torch-2.6.0+cu124`, `torchvision`, `torchaudio`, `diffusers`, `transformers`, `accelerate`, `f5-tts`, `fastapi`, `uvicorn`, `soundfile`, `imageio[ffmpeg]`, and `safetensors`.
- Verify:
  ```powershell
  & 'd:\Jarvis\jarvis-ai\.venv-media\Scripts\python.exe' -c "import torch; print('CUDA:', torch.cuda.is_available(), torch.cuda.get_device_name(0))"
  ```
  *(Output should report: `CUDA: True NVIDIA GeForce RTX 2050`)*

### 3. Node.js & npm (Frontend Vite Build)
- Verify:
  ```powershell
  node --version
  npm --version
  ```
- Build production assets:
  ```powershell
  cd frontend
  npm run build
  cd ..
  ```

### 4. Ollama Service & Models
- Ensure Ollama is running (`http://127.0.0.1:11434`):
  ```powershell
  ollama list
  ```
- Required models:
  ```powershell
  ollama pull qwen3:1.7b
  ollama pull all-minilm:22m
  ollama pull qwen2.5-coder:1.5b
  ```

---

## 🚀 Manual Step-by-Step Running (Advanced / CLI)

If you prefer to start each component in its own dedicated terminal window:

### Terminal 1: Ollama Local LLM
```powershell
ollama serve
```

### Terminal 2: Media Studio AI Engine (Port 18089)
```powershell
$env:HF_HOME = "C:\Users\Kabil\.cache\jarvis_studio"
& 'd:\Jarvis\jarvis-ai\.venv-media\Scripts\python.exe' scripts/media_studio_server.py
```

### Terminal 3: Spring Boot Core Backend (Port 18080)
```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/run.ps1 -Port 18080
```

### Terminal 4: Frontend (Optional Developer Mode with Hot Reload)
```powershell
cd frontend
npm run dev
```
*(Access live dev server at [http://localhost:5173](http://localhost:5173))*

---

## 🔍 Health Checks & Diagnostic Test Commands

Run these automated verification commands anytime to audit system health:

### 1. Complete Media Studio Health & Zero-Leak Audit
```powershell
& 'd:\Jarvis\jarvis-ai\.venv-media\Scripts\python.exe' scripts/test_media_studio.py
```
- Audits Python 3.11 environment, CUDA 12.4, RTX 2050 detection, Drive C SSD headroom, all 5 API endpoints (`/health`, `/photo`, `/animate`, `/voice`, `/compose`), and confirms **0 MB VRAM leakage**.

### 2. Verify Cached Model Weights on Drive C SSD
```powershell
& 'd:\Jarvis\jarvis-ai\.venv-media\Scripts\python.exe' scripts/download_models.py --verify-only
```
- Verifies 8-byte safetensors headers and JSON configuration integrity for all cached models.

### 3. Backend Integration Tests (Java Spring Boot)
```powershell
cd backend
mvn.cmd test -Dtest=MediaStudioTest
cd ..
```
- Tests file sanitization, directory traversal prevention, offline engine fallbacks, and tool registration in `AiToolRegistry`.

### 4. Frontend Type & Build Verification
```powershell
cd frontend
npx tsc --noEmit
npm run build
cd ..
```
- Verifies 0 TypeScript errors and builds production bundle into `backend/src/main/resources/static/`.

---

## 🛠️ Troubleshooting & Common Fixes

### 1. Media Studio Status Shows "Offline" in Frontend Header
- **Cause**: The Python FastAPI engine on port 18089 is not running.
- **Fix**: Launch `start-media-studio.bat` or run:
  ```powershell
  powershell -File scripts/start-media-studio.ps1
  ```
  Then click the refresh badge in the Media Studio header.

### 2. "Application Control policy has blocked this file" (Windows AppLocker)
- **Cause**: Windows Defender / AppLocker Zone Identifiers attached to newly downloaded `.pyd` binaries.
- **Fix**: Run in PowerShell:
  ```powershell
  Get-ChildItem -Path 'd:\Jarvis\jarvis-ai\.venv-media' -Recurse | Unblock-File
  ```

### 3. Backend Port 18080 or Media Studio Port 18089 Already in Use
- **Check active port listener**:
  ```powershell
  Get-NetTCPConnection -LocalPort 18080, 18089 -ErrorAction SilentlyContinue | Select-Object LocalPort, OwningProcess
  ```
- **Stop conflicting process**:
  ```powershell
  Stop-Process -Id <PID> -Force
  ```
- **Or specify an alternate port**:
  ```powershell
  start-web.bat -Port 18082
  ```

### 4. Hugging Face Symlink Warning on Windows
- **Message**: *"`huggingface_hub` cache-system uses symlinks by default..."*
- **Explanation**: This is normal on Windows without Developer Mode enabled. The system safely falls back to standard file caching in `C:\Users\Kabil\.cache\jarvis_studio` with zero impact on model inference or quality.

### 5. FFmpeg Missing / Not on PATH Warning
- **Resolution**: You do **NOT** need to install external FFmpeg. JARVIS bundles a standalone Windows FFmpeg executable (`ffmpeg-win-x86_64-v9.0.2.exe`) inside `imageio-ffmpeg`, automatically resolved by `media_studio_server.py`.

---

## 📂 File & Media Storage Structure

| Category | Path | Description |
| :--- | :--- | :--- |
| **Model Weights & Cache** | `C:\Users\Kabil\.cache\jarvis_studio\` | High-speed NVMe SSD cache for SD1.5, AnimateLCM, and F5-TTS |
| **Generated Photos** | `D:\Jarvis\jarvis-ai\data\media\photos\` | High-resolution generated PNG images |
| **Generated Videos** | `D:\Jarvis\jarvis-ai\data\media\videos\` | Rendered MP4 motion video clips |
| **Cloned Voices** | `D:\Jarvis\jarvis-ai\data\media\voices\` | Synthesized speech WAV audio files |
| **Uploaded Audio/Image Samples**| `D:\Jarvis\jarvis-ai\data\media\uploads\` | User reference audio and source images |
| **Desktop Studio Profile** | `D:\Jarvis\jarvis-ai\data\desktop-coding-profile\` | Isolated Chromium user data directory for desktop app |
| **RAG Knowledge Base** | `D:\Jarvis\jarvis-ai\data\documents\` | Ingested PDF, DOCX, XLSX, PPTX files |
