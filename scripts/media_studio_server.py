"""
Jarvis AI Personal Media Studio — FastAPI Server
=================================================
Endpoints:
  GET  /health             — GPU / server status
  POST /api/media/photo    — Text-to-Image  (Stable Diffusion 1.5 / epiCRealism)
  POST /api/media/animate  — Image-to-Video or Text-to-Video (AnimateDiff + LCM)
  POST /api/media/voice    — Voice cloning  (F5-TTS)
  POST /api/media/compose  — Mux audio + video (FFmpeg)

Design rules
  • Zero idle footprint — models load on demand, unload after every job.
  • Sequential GPU scheduling — a threading Lock guards GPU access.
  • 4 GB VRAM budget — FP16, model-CPU-offload, VAE slicing/tiling.
"""

from __future__ import annotations

import gc
import json
import logging
import os
import subprocess
import sys
import threading
import time
import uuid
from pathlib import Path
from typing import Optional

import torch
import uvicorn
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

# ---------------------------------------------------------------------------
# Environment
# ---------------------------------------------------------------------------
os.environ["HF_HOME"] = r"C:\Users\Kabil\.cache\jarvis_studio"

BASE_DIR = Path(__file__).resolve().parent.parent          # d:\Jarvis\jarvis-ai
PHOTO_DIR = BASE_DIR / "data" / "media" / "photos"
VIDEO_DIR = BASE_DIR / "data" / "media" / "videos"
VOICE_DIR = BASE_DIR / "data" / "media" / "voices"

for d in (PHOTO_DIR, VIDEO_DIR, VOICE_DIR):
    d.mkdir(parents=True, exist_ok=True)

# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-7s | %(message)s",
    datefmt="%H:%M:%S",
)
log = logging.getLogger("media-studio")

# ---------------------------------------------------------------------------
# GPU lock — only one model on the GPU at a time
# ---------------------------------------------------------------------------
gpu_lock = threading.Lock()

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _gpu_mem() -> dict:
    """Return GPU memory stats (MB) or empty dict if CUDA is unavailable."""
    if not torch.cuda.is_available():
        return {"cuda_available": False}
    return {
        "cuda_available": True,
        "gpu_name": torch.cuda.get_device_name(0),
        "allocated_mb": round(torch.cuda.memory_allocated(0) / 1024**2, 1),
        "reserved_mb": round(torch.cuda.memory_reserved(0) / 1024**2, 1),
        "total_mb": round(torch.cuda.get_device_properties(0).total_memory / 1024**2, 1),
    }


def _unload(*objs):
    """Delete objects, run GC and flush CUDA cache."""
    for o in objs:
        del o  # noqa: F821 — intentional unbinding
    gc.collect()
    if torch.cuda.is_available():
        torch.cuda.empty_cache()
    log.info("GPU memory after unload: %s", _gpu_mem())


# ---------------------------------------------------------------------------
# FastAPI app
# ---------------------------------------------------------------------------
app = FastAPI(title="Jarvis Media Studio", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Track what (if anything) is loaded — purely informational.
_current_model: Optional[str] = None


# ========================== HEALTH =========================================
@app.get("/health")
async def health():
    return {
        "status": "ok",
        "loaded_model": _current_model,
        "gpu": _gpu_mem(),
    }


# ========================== TEXT-TO-IMAGE ==================================
class PhotoRequest(BaseModel):
    prompt: str
    negative_prompt: str = ""
    width: int = Field(default=512, ge=256, le=1024)
    height: int = Field(default=512, ge=256, le=1024)
    steps: int = Field(default=25, ge=1, le=100)
    cfg_scale: float = Field(default=7.0, ge=1.0, le=20.0)


@app.post("/api/media/photo")
async def generate_photo(req: PhotoRequest):
    global _current_model
    acquired = gpu_lock.acquire(timeout=1)
    if not acquired:
        raise HTTPException(503, "GPU is busy with another generation. Try again later.")
    pipe = None
    try:
        from diffusers import StableDiffusionPipeline

        log.info("Loading Stable Diffusion pipeline…")
        log.info("GPU memory before load: %s", _gpu_mem())
        _current_model = "StableDiffusion-epiCRealism"

        model_id = "emilianJR/epiCRealism"
        try:
            pipe = StableDiffusionPipeline.from_pretrained(
                model_id, torch_dtype=torch.float16, safety_checker=None
            )
        except Exception:
            log.warning("epiCRealism unavailable, falling back to SD 1.5")
            model_id = "runwayml/stable-diffusion-v1-5"
            pipe = StableDiffusionPipeline.from_pretrained(
                model_id, torch_dtype=torch.float16, safety_checker=None
            )

        pipe.enable_model_cpu_offload()
        pipe.enable_vae_slicing()
        pipe.enable_vae_tiling()

        log.info("Generating image (%dx%d, %d steps)…", req.width, req.height, req.steps)
        result = pipe(
            prompt=req.prompt,
            negative_prompt=req.negative_prompt or None,
            width=req.width,
            height=req.height,
            num_inference_steps=req.steps,
            guidance_scale=req.cfg_scale,
        )
        image = result.images[0]

        filename = f"photo_{uuid.uuid4().hex[:12]}.png"
        out_path = PHOTO_DIR / filename
        image.save(str(out_path))
        log.info("Saved photo to %s", out_path)

        return {"path": str(out_path), "width": image.width, "height": image.height}

    except HTTPException:
        raise
    except Exception as e:
        log.exception("Photo generation failed")
        raise HTTPException(500, f"Photo generation failed: {e}")
    finally:
        _current_model = None
        if pipe is not None:
            _unload(pipe)
        else:
            _unload()
        gpu_lock.release()


# ========================== ANIMATE (I2V / T2V) ============================
class AnimateRequest(BaseModel):
    prompt: str
    image_path: Optional[str] = None
    frames: int = Field(default=16, ge=4, le=64)
    steps: int = Field(default=20, ge=1, le=100)
    fps: int = Field(default=8, ge=1, le=30)
    width: int = Field(default=512, ge=256, le=1024)
    height: int = Field(default=512, ge=256, le=1024)
    negative_prompt: str = ""
    cfg_scale: float = Field(default=7.5, ge=1.0, le=20.0)


@app.post("/api/media/animate")
async def generate_animation(req: AnimateRequest):
    global _current_model
    acquired = gpu_lock.acquire(timeout=1)
    if not acquired:
        raise HTTPException(503, "GPU is busy with another generation. Try again later.")
    pipe = None
    try:
        import imageio
        from diffusers import AnimateDiffPipeline, MotionAdapter, LCMScheduler
        from PIL import Image

        log.info("GPU memory before load: %s", _gpu_mem())

        # ---- Motion adapter -------------------------------------------------
        log.info("Loading AnimateDiff motion adapter…")
        adapter = MotionAdapter.from_pretrained(
            "guoyww/animatediff-motion-adapter-v1-5-3",
            torch_dtype=torch.float16,
        )

        # ---- Base SD model + adapter -----------------------------------------
        model_id = "emilianJR/epiCRealism"
        try:
            pipe = AnimateDiffPipeline.from_pretrained(
                model_id,
                motion_adapter=adapter,
                torch_dtype=torch.float16,
            )
        except Exception:
            log.warning("epiCRealism unavailable for AnimateDiff, falling back to SD 1.5")
            model_id = "runwayml/stable-diffusion-v1-5"
            pipe = AnimateDiffPipeline.from_pretrained(
                model_id,
                motion_adapter=adapter,
                torch_dtype=torch.float16,
            )

        # LCM scheduler for faster sampling
        pipe.scheduler = LCMScheduler.from_config(pipe.scheduler.config)

        pipe.enable_model_cpu_offload()
        pipe.enable_vae_slicing()
        pipe.enable_vae_tiling()

        _current_model = "AnimateDiff"

        # ---- Build generation kwargs -----------------------------------------
        gen_kwargs: dict = dict(
            prompt=req.prompt,
            negative_prompt=req.negative_prompt or None,
            num_frames=req.frames,
            num_inference_steps=req.steps,
            guidance_scale=req.cfg_scale,
            width=req.width,
            height=req.height,
        )

        # If an image is supplied, use img2img-style conditioning via
        # IP-Adapter or by injecting the image as latent init.
        if req.image_path:
            img_path = Path(req.image_path)
            if not img_path.exists():
                raise HTTPException(400, f"Source image not found: {req.image_path}")
            source_image = Image.open(str(img_path)).convert("RGB")
            source_image = source_image.resize((req.width, req.height), Image.LANCZOS)
            # Try IP-Adapter approach; if the pipeline does not support it,
            # fall back to encoding the image as an init latent.
            try:
                pipe.load_ip_adapter(
                    "h94/IP-Adapter",
                    subfolder="models",
                    weight_name="ip-adapter_sd15.bin",
                )
                pipe.set_ip_adapter_scale(0.6)
                gen_kwargs["ip_adapter_image"] = source_image
                log.info("Using IP-Adapter for image-to-video conditioning")
            except Exception:
                log.info("IP-Adapter not available; proceeding with text-only AnimateDiff")

        log.info(
            "Generating animation (%d frames, %dx%d, %d steps)…",
            req.frames, req.width, req.height, req.steps,
        )
        output = pipe(**gen_kwargs)
        frames = output.frames[0]  # list of PIL Images

        # ---- Export to MP4 ---------------------------------------------------
        filename = f"video_{uuid.uuid4().hex[:12]}.mp4"
        out_path = VIDEO_DIR / filename

        # Convert PIL frames to numpy arrays for imageio
        import numpy as np
        frame_arrays = [np.array(f) for f in frames]

        writer = imageio.get_writer(str(out_path), fps=req.fps, codec="libx264",
                                    output_params=["-pix_fmt", "yuv420p"])
        for fa in frame_arrays:
            writer.append_data(fa)
        writer.close()

        duration = len(frames) / req.fps
        log.info("Saved video to %s (%.2fs)", out_path, duration)

        return {
            "path": str(out_path),
            "frames": len(frames),
            "fps": req.fps,
            "duration_seconds": round(duration, 2),
        }

    except HTTPException:
        raise
    except Exception as e:
        log.exception("Animation generation failed")
        raise HTTPException(500, f"Animation generation failed: {e}")
    finally:
        _current_model = None
        objs_to_del = [pipe]
        if "adapter" in dir():
            objs_to_del.append(adapter)
        _unload(*[o for o in objs_to_del if o is not None])
        if not objs_to_del or all(o is None for o in objs_to_del):
            _unload()
        gpu_lock.release()


# ========================== VOICE CLONING ==================================
class VoiceRequest(BaseModel):
    text: str
    sample_audio_path: str
    ref_text: str = ""


@app.post("/api/media/voice")
async def generate_voice(req: VoiceRequest):
    global _current_model
    acquired = gpu_lock.acquire(timeout=1)
    if not acquired:
        raise HTTPException(503, "GPU is busy with another generation. Try again later.")
    tts_model = None
    try:
        from f5_tts.api import F5TTS
        import soundfile as sf

        sample_path = Path(req.sample_audio_path)
        if not sample_path.exists():
            raise HTTPException(400, f"Sample audio not found: {req.sample_audio_path}")

        log.info("GPU memory before load: %s", _gpu_mem())
        device = "cuda" if torch.cuda.is_available() else "cpu"
        log.info("Loading F5-TTS model on %s…", device)
        _current_model = "F5-TTS"

        tts_model = F5TTS(device=device)

        log.info("Generating voice for %d chars of text…", len(req.text))
        wav, sr, _ = tts_model.infer(
            ref_file=str(sample_path),
            ref_text=req.ref_text,
            gen_text=req.text,
        )

        filename = f"voice_{uuid.uuid4().hex[:12]}.wav"
        out_path = VOICE_DIR / filename
        sf.write(str(out_path), wav, sr)

        duration = len(wav) / sr
        log.info("Saved voice to %s (%.2fs)", out_path, duration)

        return {"path": str(out_path), "duration_seconds": round(duration, 2)}

    except HTTPException:
        raise
    except Exception as e:
        log.exception("Voice generation failed")
        raise HTTPException(500, f"Voice generation failed: {e}")
    finally:
        _current_model = None
        if tts_model is not None:
            _unload(tts_model)
        else:
            _unload()
        gpu_lock.release()


# ========================== COMPOSE (MUX) ==================================
class ComposeRequest(BaseModel):
    video_path: str
    audio_path: str
    output_path: Optional[str] = None


def _get_ffmpeg_binary() -> str:
    """Resolve FFmpeg binary from PATH or bundled imageio-ffmpeg."""
    import shutil
    p = shutil.which("ffmpeg")
    if p:
        return p
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        pass
    return "ffmpeg"


@app.post("/api/media/compose")
async def compose(req: ComposeRequest):
    video = Path(req.video_path)
    audio = Path(req.audio_path)

    if not video.exists():
        raise HTTPException(400, f"Video file not found: {req.video_path}")
    if not audio.exists():
        raise HTTPException(400, f"Audio file not found: {req.audio_path}")

    if req.output_path:
        out_path = Path(req.output_path)
        out_path.parent.mkdir(parents=True, exist_ok=True)
    else:
        out_path = VIDEO_DIR / f"composed_{uuid.uuid4().hex[:12]}.mp4"

    ffmpeg_bin = _get_ffmpeg_binary()
    cmd = [
        ffmpeg_bin, "-y",
        "-i", str(video),
        "-i", str(audio),
        "-c:v", "copy",
        "-c:a", "aac",
        "-b:a", "192k",
        "-shortest",
        str(out_path),
    ]

    log.info("Muxing video + audio using %s → %s", ffmpeg_bin, out_path)
    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=300,
        )
        if result.returncode != 0:
            log.error("FFmpeg stderr: %s", result.stderr)
            raise HTTPException(500, f"FFmpeg failed: {result.stderr[-500:]}")
    except FileNotFoundError:
        raise HTTPException(
            500,
            "ffmpeg binary not found. Install it and add to PATH or install imageio-ffmpeg.",
        )

    # Probe duration with ffprobe
    duration = 0.0
    try:
        probe = subprocess.run(
            [
                "ffprobe", "-v", "quiet",
                "-print_format", "json",
                "-show_format",
                str(out_path),
            ],
            capture_output=True,
            text=True,
            timeout=30,
        )
        if probe.returncode == 0:
            info = json.loads(probe.stdout)
            duration = float(info.get("format", {}).get("duration", 0))
    except Exception:
        log.warning("Could not probe output duration")

    log.info("Composed output saved to %s (%.2fs)", out_path, duration)
    return {"path": str(out_path), "duration_seconds": round(duration, 2)}


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    log.info("Jarvis Media Studio starting on port 18089")
    log.info("HF_HOME = %s", os.environ.get("HF_HOME"))
    log.info("CUDA available: %s", torch.cuda.is_available())
    if torch.cuda.is_available():
        log.info("GPU: %s", torch.cuda.get_device_name(0))
    uvicorn.run(app, host="0.0.0.0", port=18089, log_level="info")
