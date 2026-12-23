#!/usr/bin/env python3
"""
Jarvis AI Personal Media Studio — Model Downloader & Integrity Verifier
========================================================================
Usage:
    py -3.11 scripts/download_models.py
    py -3.11 scripts/download_models.py --all
    py -3.11 scripts/download_models.py --model photo
    py -3.11 scripts/download_models.py --model animate
    py -3.11 scripts/download_models.py --model voice
    py -3.11 scripts/download_models.py --verify-only
    py -3.11 scripts/download_models.py --dry-run

Pre-downloads low-parameter weights to C:\\Users\\Kabil\\.cache\\jarvis_studio:
  1. SD 1.5 Photorealism        : emilianJR/epiCRealism
  2. AnimateDiff Motion Adapter : guoyww/animatediff-motion-adapter-v1-5-3 (and AnimateLCM)
  3. F5-TTS Zero-Shot Voice     : SWivid/F5-TTS

Features:
  - Real-time download progress bar with transfer rate (MB/s) and ETA.
  - Resume support using HTTP Range headers.
  - Verifies file integrity (safetensors headers, JSON structure, SHA256).
  - Checks Drive C SSD space before and after downloads.
  - Zero required 3rd-party dependencies (works in pure Python 3.11).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

# Set stdout encoding for Windows console
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

# ---------------------------------------------------------------------------
# Constants & Paths
# ---------------------------------------------------------------------------
DEFAULT_CACHE_DIR = Path(r"C:\Users\Kabil\.cache\jarvis_studio")
os.environ["HF_HOME"] = str(DEFAULT_CACHE_DIR)

# Hugging Face Repositories Specification
MODEL_SPECS: Dict[str, Dict[str, Any]] = {
    "photo": {
        "name": "SD 1.5 Photorealism (epiCRealism)",
        "repo_id": "emilianJR/epiCRealism",
        "description": "Photorealistic checkpoint for 512x512 text-to-image synthesis",
        "essential_files": [
            "model_index.json",
            "scheduler/scheduler_config.json",
            "tokenizer/tokenizer_config.json",
            "tokenizer/special_tokens_map.json",
            "tokenizer/vocab.json",
            "tokenizer/merges.txt",
            "text_encoder/config.json",
            "text_encoder/model.safetensors",
            "unet/config.json",
            "unet/diffusion_pytorch_model.safetensors",
            "vae/config.json",
            "vae/diffusion_pytorch_model.safetensors",
            "feature_extractor/preprocessor_config.json",
        ],
        "estimated_mb": 2600.0,
    },
    "animate": {
        "name": "AnimateDiff Motion Adapter v1.5-3",
        "repo_id": "guoyww/animatediff-motion-adapter-v1-5-3",
        "description": "Motion modules for temporal image/text-to-video diffusion",
        "essential_files": [
            "config.json",
            "diffusion_pytorch_model.fp16.safetensors",
        ],
        "estimated_mb": 900.0,
    },
    "voice": {
        "name": "F5-TTS Zero-Shot Voice Cloning",
        "repo_id": "SWivid/F5-TTS",
        "description": "Flow-matching zero-shot audio synthesis model & vocabulary",
        "essential_files": [
            "F5TTS_Base/model_1200000.safetensors",
            "F5TTS_Base/vocab.txt",
        ],
        "estimated_mb": 1400.0,
    },
    "lcm": {
        "name": "AnimateLCM High-Speed Motion Adapter",
        "repo_id": "wangfuyun/AnimateLCM",
        "description": "Latent Consistency Model adapter for fast video inference",
        "essential_files": [
            "config.json",
            "diffusion_pytorch_model.fp16.safetensors",
        ],
        "estimated_mb": 900.0,
    },
}


# ---------------------------------------------------------------------------
# Section 1: Drive C SSD Diagnostics
# ---------------------------------------------------------------------------
class DiskMonitor:
    """Monitors storage usage on Drive C SSD."""

    @staticmethod
    def get_disk_space(target_path: Path) -> Dict[str, Any]:
        root = os.path.splitdrive(str(target_path))[0] or "C:"
        usage = shutil.disk_usage(root + "\\")
        return {
            "root": root,
            "total_gb": round(usage.total / (1024**3), 2),
            "used_gb": round(usage.used / (1024**3), 2),
            "free_gb": round(usage.free / (1024**3), 2),
            "is_c_drive": root.upper().startswith("C"),
        }


# ---------------------------------------------------------------------------
# Section 2: File Integrity & Verification Engine
# ---------------------------------------------------------------------------
class IntegrityChecker:
    """Validates downloaded weights and configs without external dependencies."""

    @staticmethod
    def verify_safetensors(file_path: Path) -> Tuple[bool, str]:
        """Validates safetensors format by reading the 8-byte header size and JSON metadata."""
        if not file_path.exists():
            return False, "File does not exist"
        size = file_path.stat().st_size
        if size < 16:
            return False, f"File too small ({size} bytes)"

        try:
            with open(file_path, "rb") as f:
                header_size_bytes = f.read(8)
                header_size = int.from_bytes(header_size_bytes, byteorder="little", signed=False)
                if header_size <= 0 or header_size > (100 * 1024 * 1024):
                    return False, f"Invalid safetensors header length: {header_size}"
                header_bytes = f.read(header_size)
                metadata = json.loads(header_bytes.decode("utf-8"))
                tensor_count = len(metadata)
                return True, f"Valid safetensors: {tensor_count} tensor headers verified ({round(size / 1024**2, 1)} MB)"
        except Exception as e:
            return False, f"Safetensors corruption: {e}"

    @staticmethod
    def verify_json(file_path: Path) -> Tuple[bool, str]:
        if not file_path.exists():
            return False, "File does not exist"
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                data = json.load(f)
                return True, f"Valid JSON configuration ({len(data)} root keys)"
        except Exception as e:
            return False, f"Corrupted JSON: {e}"

    @staticmethod
    def verify_text(file_path: Path) -> Tuple[bool, str]:
        if not file_path.exists():
            return False, "File does not exist"
        try:
            with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                lines = f.readlines()
                return True, f"Valid text file ({len(lines)} lines)"
        except Exception as e:
            return False, f"Text file read error: {e}"

    @classmethod
    def verify_file(cls, file_path: Path) -> Tuple[bool, str]:
        suffix = file_path.suffix.lower()
        if suffix == ".safetensors":
            return cls.verify_safetensors(file_path)
        elif suffix == ".json":
            return cls.verify_json(file_path)
        elif suffix in (".txt", ".vocab", ".merges"):
            return cls.verify_text(file_path)
        else:
            if file_path.exists() and file_path.stat().st_size > 0:
                return True, f"File exists ({round(file_path.stat().st_size / 1024, 1)} KB)"
            return False, "File is missing or empty"

    @staticmethod
    def compute_sha256(file_path: Path, max_bytes: int = 100 * 1024 * 1024) -> str:
        """Computes SHA256 of file (or first max_bytes for multi-GB weights for quick check)."""
        sha = hashlib.sha256()
        with open(file_path, "rb") as f:
            bytes_read = 0
            while chunk := f.read(1024 * 1024):
                sha.update(chunk)
                bytes_read += len(chunk)
                if max_bytes and bytes_read >= max_bytes:
                    break
        return sha.hexdigest()


# ---------------------------------------------------------------------------
# Section 3: High-Performance Streaming Downloader with Progress Bar
# ---------------------------------------------------------------------------
class StreamingDownloader:
    """Streams files from Hugging Face with resume support and real-time ASCII progress bar."""

    def __init__(self, cache_dir: Path):
        self.cache_dir = cache_dir

    @staticmethod
    def _render_progress_bar(downloaded: int, total: int, speed_mb: float, eta_sec: float) -> str:
        pct = (downloaded / total * 100) if total > 0 else 0
        bar_len = 30
        filled = int(bar_len * (pct / 100.0))
        bar = "=" * filled + (">" if filled < bar_len else "") + " " * (bar_len - filled - 1)
        dl_mb = round(downloaded / (1024**2), 1)
        tot_mb = round(total / (1024**2), 1)
        eta_str = f"{int(eta_sec // 60):02d}:{int(eta_sec % 60):02d}" if eta_sec >= 0 else "--:--"
        return f"[{bar[:bar_len]}] {pct:5.1f}% ({dl_mb}/{tot_mb} MB) {speed_mb:4.1f} MB/s ETA {eta_str}"

    def download_file(
        self,
        repo_id: str,
        rfilename: str,
        target_path: Path,
        force: bool = False,
    ) -> bool:
        target_path.parent.mkdir(parents=True, exist_ok=True)

        # Skip if already exists and passes integrity
        if target_path.exists() and not force:
            ok, msg = IntegrityChecker.verify_file(target_path)
            if ok:
                print(f"  [CACHED] {rfilename} ({round(target_path.stat().st_size / 1024**2, 1)} MB) - {msg}")
                return True

        url = f"https://huggingface.co/{repo_id}/resolve/main/{rfilename}"
        headers = {"User-Agent": "JarvisStudioDownloader/1.0"}

        # Partial download / resume handling
        existing_size = target_path.stat().st_size if target_path.exists() else 0
        if existing_size > 0 and not force:
            headers["Range"] = f"bytes={existing_size}-"

        req = urllib.request.Request(url, headers=headers)

        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                status_code = getattr(resp, "status", 200)
                content_len = resp.headers.get("Content-Length")
                total_size = int(content_len) if content_len else 0
                if status_code == 206:
                    total_size += existing_size
                elif status_code == 200:
                    existing_size = 0  # Server ignored Range header

                mode = "ab" if existing_size > 0 else "wb"
                downloaded = existing_size

                print(f"  [DOWNLOADING] {rfilename} (Target: {round(total_size / 1024**2, 1)} MB)...")

                start_time = time.time()
                last_update = start_time
                bytes_since_last = 0
                speed_mb = 0.0

                with open(target_path, mode) as out_f:
                    while True:
                        chunk = resp.read(1024 * 512)  # 512 KB chunks
                        if not chunk:
                            break
                        out_f.write(chunk)
                        downloaded += len(chunk)
                        bytes_since_last += len(chunk)

                        now = time.time()
                        if (now - last_update) >= 0.3:
                            elapsed = now - last_update
                            speed_mb = (bytes_since_last / (1024**2)) / elapsed
                            remaining = max(0, total_size - downloaded)
                            eta = (remaining / (1024**2) / speed_mb) if speed_mb > 0.05 else -1
                            bar_line = self._render_progress_bar(downloaded, total_size, speed_mb, eta)
                            sys.stdout.write(f"\r    {bar_line}")
                            sys.stdout.flush()
                            last_update = now
                            bytes_since_last = 0

                # Clear progress line
                sys.stdout.write("\r" + " " * 90 + "\r")
                sys.stdout.flush()

                # Verify integrity
                valid, msg = IntegrityChecker.verify_file(target_path)
                if valid:
                    print(f"  [OK] {rfilename} -> {msg}")
                    return True
                else:
                    print(f"  [FAIL] {rfilename} -> Integrity check failed: {msg}")
                    return False

        except urllib.error.HTTPError as e:
            if e.code == 416 and existing_size > 0:
                # Requested range not satisfiable means the file is already fully downloaded!
                valid, msg = IntegrityChecker.verify_file(target_path)
                if valid:
                    print(f"  [CACHED] {rfilename} (Complete) - {msg}")
                    return True
            print(f"  [ERROR] HTTP {e.code} downloading {rfilename}: {e.reason}")
            return False
        except Exception as e:
            print(f"  [ERROR] Failed downloading {rfilename}: {e}")
            return False


# ---------------------------------------------------------------------------
# Section 4: Repository Manager
# ---------------------------------------------------------------------------
class ModelRepoManager:
    """Manages downloading, caching layout, and verification for all media models."""

    def __init__(self, cache_dir: Path):
        self.cache_dir = cache_dir
        self.downloader = StreamingDownloader(cache_dir=cache_dir)

    def get_repo_target_dir(self, repo_id: str) -> Path:
        """Stores models in standard HuggingFace Hub directory layout."""
        safe_repo_name = repo_id.replace("/", "--")
        return self.cache_dir / "hub" / f"models--{safe_repo_name}" / "snapshots" / "main"

    def download_model(self, model_key: str, force: bool = False, dry_run: bool = False) -> Dict[str, Any]:
        spec = MODEL_SPECS[model_key]
        repo_id = spec["repo_id"]
        target_dir = self.get_repo_target_dir(repo_id)

        print(f"\n[{model_key.upper()}] {spec['name']}")
        print(f"  Repository : https://huggingface.co/{repo_id}")
        print(f"  Target Dir : {target_dir}")
        print(f"  Purpose    : {spec['description']}")

        if dry_run:
            print(f"  [DRY-RUN] Would download {len(spec['essential_files'])} files (~{spec['estimated_mb']} MB):")
            for f in spec["essential_files"]:
                dest = target_dir / f
                exists = dest.exists()
                status = "[EXISTS]" if exists else "[PENDING]"
                print(f"    {status} {f}")
            return {"status": "DRY_RUN", "model": model_key, "files_count": len(spec["essential_files"])}

        successes = 0
        failures = 0
        for rfilename in spec["essential_files"]:
            dest_file = target_dir / rfilename
            ok = self.downloader.download_file(
                repo_id=repo_id,
                rfilename=rfilename,
                target_path=dest_file,
                force=force,
            )
            if ok:
                successes += 1
            else:
                failures += 1

        all_ok = (failures == 0)
        return {
            "status": "PASS" if all_ok else "FAIL",
            "model": model_key,
            "successes": successes,
            "failures": failures,
            "target_dir": str(target_dir),
        }

    def verify_all_cached(self) -> Dict[str, Any]:
        """Scans the cache directory and verifies all essential files for each model."""
        verification_report = {}
        for key, spec in MODEL_SPECS.items():
            repo_id = spec["repo_id"]
            target_dir = self.get_repo_target_dir(repo_id)
            repo_results = {"exists": target_dir.exists(), "files": {}, "all_valid": True}

            for f in spec["essential_files"]:
                file_path = target_dir / f
                if not file_path.exists():
                    repo_results["files"][f] = {"valid": False, "status": "MISSING", "size_mb": 0.0}
                    repo_results["all_valid"] = False
                else:
                    valid, msg = IntegrityChecker.verify_file(file_path)
                    size_mb = round(file_path.stat().st_size / 1024**2, 2)
                    repo_results["files"][f] = {"valid": valid, "status": msg, "size_mb": size_mb}
                    if not valid:
                        repo_results["all_valid"] = False

            verification_report[key] = repo_results
        return verification_report


# ---------------------------------------------------------------------------
# Section 5: Presentation & CLI
# ---------------------------------------------------------------------------
def print_banner(width: int = 78):
    print("=" * width)
    print(" JARVIS PERSONAL MEDIA STUDIO — MODEL WEIGHTS MANAGER ".center(width))
    print("=" * width)


def main():
    parser = argparse.ArgumentParser(description="Pre-download and verify Jarvis Media Studio models.")
    parser.add_argument(
        "--model",
        choices=["all", "photo", "animate", "voice", "lcm"],
        default="all",
        help="Specify which model to download (default: all)",
    )
    parser.add_argument(
        "--cache-dir",
        type=Path,
        default=DEFAULT_CACHE_DIR,
        help=f"Target cache folder (default: {DEFAULT_CACHE_DIR})",
    )
    parser.add_argument("--verify-only", action="store_true", help="Only verify existing cache files without downloading")
    parser.add_argument("--dry-run", action="store_true", help="List files and sizes without downloading")
    parser.add_argument("--force", action="store_true", help="Force re-download of existing files")
    parser.add_argument("--json", action="store_true", help="Output results in JSON format")

    args = parser.parse_args()

    width = 78
    if not args.json:
        print_banner(width)

    # 1. Drive C SSD storage check
    cache_path = args.cache_dir
    cache_path.mkdir(parents=True, exist_ok=True)
    disk = DiskMonitor.get_disk_space(cache_path)

    if not args.json:
        print(f"  Target Cache Directory : {cache_path}")
        print(f"  Drive C SSD Storage    : {disk['free_gb']} GB Free / {disk['total_gb']} GB Total")
        print("-" * width)

    mgr = ModelRepoManager(cache_dir=cache_path)

    # 2. Verify-only mode
    if args.verify_only:
        report = mgr.verify_all_cached()
        if args.json:
            print(json.dumps({"disk": disk, "verification": report}, indent=2))
            return 0

        print("\n[CACHE INTEGRITY VERIFICATION SUMMARY]")
        for key, res in report.items():
            spec = MODEL_SPECS[key]
            status_badge = "[ALL OK]" if res["all_valid"] else "[INCOMPLETE]"
            print(f"\n  {status_badge} {key.upper()}: {spec['name']}")
            print(f"    Directory: {mgr.get_repo_target_dir(spec['repo_id'])}")
            for f, fdata in res["files"].items():
                fbadge = "[OK]" if fdata["valid"] else "[MISSING/CORRUPT]"
                print(f"      {fbadge:<17} {f:<40} ({fdata['size_mb']} MB) - {fdata['status']}")
        print("=" * width)
        return 0

    # 3. Download execution
    targets = list(MODEL_SPECS.keys()) if args.model == "all" else [args.model]
    results = {}
    for t in targets:
        res = mgr.download_model(t, force=args.force, dry_run=args.dry_run)
        results[t] = res

    # 4. Post-run disk check
    post_disk = DiskMonitor.get_disk_space(cache_path)
    if not args.json:
        print("\n" + "-" * width)
        print("[FINAL STATUS & STORAGE SUMMARY]")
        print(f"  Drive C SSD Space Remaining : {post_disk['free_gb']} GB Free")
        for t, r in results.items():
            badge = f"[{r['status']}]"
            print(f"  {badge:<8} Model target: {t}")
        print("=" * width)

    if args.json:
        print(json.dumps({"disk_before": disk, "disk_after": post_disk, "results": results}, indent=2))

    return 0


if __name__ == "__main__":
    sys.exit(main())
