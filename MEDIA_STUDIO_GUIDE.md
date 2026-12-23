# JARVIS AI — Personal Media Studio Complete Running Guide
### AI Photo Generation, Image-to-Video Animation & Zero-Shot Voice Cloning
**Optimized for Laptop Hardware**: NVIDIA GeForce RTX 2050 (4GB VRAM) • AMD Ryzen 5 • 8GB RAM • Drive C NVMe SSD

---

## ⚡ Quick Start: How to Run in 2 Steps

### Step 1: Start the Media Studio Engine (Port 18089)
Double-click `start-media-studio.bat` in the project root, or run in PowerShell:
```powershell
powershell -File scripts/start-media-studio.ps1
```
* **What it does**: Activates the isolated Python 3.11 GPU environment (`.venv-media`), configures Drive C SSD caching (`C:\Users\Kabil\.cache\jarvis_studio`), and starts the FastAPI GPU worker on `http://127.0.0.1:18089`.
* **Zero Idle Footprint**: When idle, VRAM usage is **0.0 MB** and CPU usage is **0%**. Your laptop runs at full speed for normal work.

### Step 2: Start JARVIS AI (Web UI & Backend)
Double-click `start-web.bat` (or `start.bat`) in the project root:
```cmd
start-web.bat
```
* **What it does**: Starts the Spring Boot backend on port `18080` and opens your default browser at [http://127.0.0.1:18080](http://127.0.0.1:18080) (or [http://localhost:5173](http://localhost:5173) in dev mode).
* Click the **Media Studio** tab (**Clapperboard icon**) in the sidebar navigation.

---

## 🎨 Creative Capabilities & How to Use Them

### 1. Photo Generation (Text-to-Image)
* **Model**: `epiCRealism / SD 1.5` (860M parameters, FP16).
* **Generation Time**: **4 to 8 seconds** on RTX 2050 (~2.2 GB VRAM peak).
* **How to use**:
  1. Open the **Photo** tab in Media Studio.
  2. Enter your image prompt (e.g. *"portrait of a cybernetic warrior, neon glowing armor, dramatic cinematic lighting, 8k"*).
  3. *(Optional)* Expand **Negative Prompt** to exclude unwanted artifacts.
  4. Select resolution: **512x512** (Recommended for 4GB VRAM) or **768x768**.
  5. Select inference step preset:
     * **Fast (15 steps)**: ~4 seconds, great for rapid drafting.
     * **Balanced (25 steps)**: ~7 seconds, standard quality.
     * **Quality (40 steps)**: ~11 seconds, maximum detail.
  6. Click **Generate Photo**.
  7. Preview the result, download as `.png`, or click **"Animate into Video"** to send it directly to the video tab.

---

### 2. Image-to-Video Animation (I2V) & Text-to-Video
* **Model**: `AnimateDiff + LCM Motion / Wan 2.1` (860M–1.3B parameters).
* **Generation Time**: **45 to 90 seconds** per 16-frame clip (~3.4 GB VRAM peak with tiled VAE).
* **How to use**:
  1. Open the **Video** tab in Media Studio.
  2. **To Animate an Image (Image-to-Video)**:
     * Drag and drop any photo (`.png`, `.jpg`, `.webp`) into the upload dropzone, OR click **"Use Generated Photo"** from your gallery.
  3. **To Generate Directly from Text (Text-to-Video)**:
     * Leave the image dropzone empty.
  4. In the **Motion Prompt** box, describe the movement (e.g. *"slow cinematic drone shot, camera zoom in, neon signs flickering, gentle wind"*).
  5. Adjust settings:
     * **Frames**: 16 frames (at 8 FPS = 2.0s duration).
     * **Step Presets**: **Fast (12)**, **Standard (20)**, or **Smooth (28)**.
     * **FPS**: 8 FPS (cinematic smooth) or 12 FPS.
  6. Click **Generate Video**.
  7. Watch the progress bar (conditioning → AnimateDiff → MP4 encoding).
  8. Preview in the in-app player with loop controls and click **Download Video (MP4)**.

---

### 3. Voice Generation & Zero-Shot Voice Cloning
* **Model**: `F5-TTS` (385M parameters, #1 benchmarked open-source voice cloning model).
* **Generation Time**: **2 to 5 seconds** (~1.6 GB VRAM peak).
* **How to use**:
  1. Open the **Voice** tab in Media Studio.
  2. **Step 1 - Upload Sample Audio**:
     * Drag and drop any **3 to 10 second audio clip** of any voice (`.wav`, `.mp3`, `.ogg`, `.m4a`).
     * Use the built-in mini audio player to listen and confirm the sample voice.
  3. **Step 2 - Reference Transcript** *(Optional)*:
     * Type what the speaker says in the sample audio (boosts acoustic phonetic matching).
  4. **Step 3 - Target Script**:
     * Type the dialogue or narration text you want the voice to speak.
  5. **Step 4 - Synthesize**:
     * Click **Generate Speech**.
     * Preview the audio waveform, listen to the cloned speech, and click **Download Voice (WAV)**.

---

### 4. Video + Voice Composition (FFmpeg Synchronizer)
* **Engine**: Bundled Libx264 + AAC Audio Muxer.
* **Execution Time**: **< 1 second** (lossless stream copy).
* **How to use**:
  1. Open the **Compose** tab in Media Studio.
  2. Select your video from the **Generated Videos** dropdown.
  3. Select your cloned audio from the **Generated Voices** dropdown.
  4. Click **Merge Video + Voice**.
  5. Preview your final combined video with synchronized audio and click **Download MP4**.

---

### 5. Chat with JARVIS Using Conversational Tools
You can also ask JARVIS directly in the main AI Chat:
* *"Jarvis, generate a photo of an ancient temple overgrown with neon glowing trees."*
* *"Jarvis, animate this image with flying birds and drifting clouds."*
* *"Jarvis, clone this voice sample and speak: Welcome to the future of personal AI."*
The backend invokes `MediaStudioService` automatically via `AiToolRegistry` with user confirmation gating.

---

## 🛠️ Architecture & Hardware Safeguards

```
+------------------------------------------------------------------------+
|                          JARVIS AI MEDIA STUDIO                        |
|                                                                        |
|  [React Web UI]            [Spring Boot Backend]         [Python Engine]   |
|   Port 5173 / 18080  <--->  Port 18080 (REST Proxy) <--->  Port 18089     |
|                                                                        |
|  • Zero Idle VRAM          • Schedulers.boundedElastic  • PyTorch 2.6  |
|  • File Stream Proxy       • Directory Traversal Guard  • CUDA 12.4    |
|  • Audio/Video Players     • AiToolRegistry Tool Gating • RTX 2050     |
+------------------------------------------------------------------------+
                                    |
          +-------------------------+-------------------------+
          |                                                   |
[Drive C NVMe SSD Cache]                             [Sequential GPU Lock]
C:\Users\Kabil\.cache\jarvis_studio                  Only 1 model in VRAM at once:
• Layer-offloaded streaming                          • Photo: ~2.2 GB VRAM
• Safetensors memory-mapping (mmap)                  • Video: ~3.4 GB VRAM
• 0 MB RAM thrashing / No page freezing              • Voice: ~1.6 GB VRAM
```

---

## 📋 Complete Manual Setup & Installation (One-Time)

If you ever reinstall or migrate to a new machine:

### 1. Ensure Python 3.11 is Installed
```powershell
py -3.11 --version
```
*(If missing, run: `winget install Python.Python.3.11 --accept-package-agreements`)*

### 2. Run the Automated Studio Installer
```powershell
powershell -ExecutionPolicy Bypass -File scripts/setup-media-studio.ps1
```
This automatically:
* Creates `d:\Jarvis\jarvis-ai\.venv-media` using Python 3.11.
* Installs `torch`, `torchvision`, `torchaudio` with CUDA 12.4.
* Installs `diffusers`, `transformers`, `accelerate`, `f5-tts`, `soundfile`, `imageio[ffmpeg]`, and `fastapi`.
* Configures SSD caching at `C:\Users\Kabil\.cache\jarvis_studio`.

### 3. Build Frontend & Backend
```powershell
# Build frontend bundle:
cd frontend
npm run build
cd ..

# Compile backend:
cd backend
mvn.cmd test-compile -q
cd ..
```

---

## 🔍 Verification & Diagnostic Commands

Run these anytime to audit system health:

### 1. Run Complete Media Studio Health & Memory Leak Audit
```powershell
& 'd:\Jarvis\jarvis-ai\.venv-media\Scripts\python.exe' scripts/test_media_studio.py
```
* **Checks**: Python 3.11, CUDA 12.4, RTX 2050 detection, Drive C SSD headroom, 5/5 API endpoint contracts, and zero-idle VRAM leak verification.

### 2. Verify Cached Model Weights on Drive C SSD
```powershell
& 'd:\Jarvis\jarvis-ai\.venv-media\Scripts\python.exe' scripts/download_models.py --verify-only
```
* **Checks**: Safetensors 8-byte headers, JSON configs, and model integrity for photo, video, and voice models.

### 3. Run Backend Spring Boot Integration Tests
```powershell
cd backend
mvn.cmd test -Dtest=MediaStudioTest
cd ..
```
* **Checks**: File upload sanitization, directory traversal protection, offline engine fallbacks, and tool registration in `AiToolRegistry`.

---

## ❓ Troubleshooting & FAQs

### Q1: The Media Studio header says "RTX 2050 • Offline"
* **Fix**: The Python media engine is not running. Start it in a terminal:
  ```powershell
  powershell -File scripts/start-media-studio.ps1
  ```
  Then click the refresh button in the Media Studio header.

### Q2: "Application Control policy has blocked this file" error in Python
* **Cause**: Windows Defender / AppLocker Zone Identifier on downloaded `.pyd` files.
* **Fix**: Run in PowerShell:
  ```powershell
  Get-ChildItem -Path 'd:\Jarvis\jarvis-ai\.venv-media' -Recurse | Unblock-File
  ```

### Q3: How do I change the Media Studio port?
* **Default**: `18089` (avoids conflict with JARVIS backend on `18080` and voice clone server on `18088`).
* To change, start with:
  ```powershell
  & 'd:\Jarvis\jarvis-ai\.venv-media\Scripts\python.exe' scripts/media_studio_server.py --port 18090
  ```
  And update `JARVIS_MEDIA_STUDIO_URL=http://127.0.0.1:18090` in `.env`.

### Q4: Does generating video slow down my laptop while gaming or working?
* **No**: The Python server uses `gpu_lock` and runs at balanced priority. When not generating, models are completely deleted from memory (`del pipe; gc.collect(); torch.cuda.empty_cache()`), leaving **100% of your RTX 2050 VRAM and CPU free**.

---

## 📂 File Storage Locations

| Media Type | Storage Directory |
| :--- | :--- |
| **Generated Photos** | `d:\Jarvis\jarvis-ai\data\media\photos\` |
| **Generated Videos** | `d:\Jarvis\jarvis-ai\data\media\videos\` |
| **Cloned Voice Audio** | `d:\Jarvis\jarvis-ai\data\media\voices\` |
| **Uploaded Voice & Image Samples** | `d:\Jarvis\jarvis-ai\data\media\uploads\` |
| **Model Weights & Cache** | `C:\Users\Kabil\.cache\jarvis_studio\` |
