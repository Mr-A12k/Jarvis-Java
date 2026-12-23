"""Fetch a pinned multilingual whisper.cpp model with resumable, verified ranges."""
import argparse
import hashlib
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

MODELS = {
    "tiny": (32152673, "818710568da3ca15689e31a743197b520007872ff9576237bda97bd1b469c3d7"),
    "small": (190085487, "ae85e4a935d7a567bd102fe55afc16bb595bdb618e11b2fc7591bc08120411bb"),
}
CHUNK = 1024 * 1024


def fetch(name, workers):
    size, checksum = MODELS[name]
    target = Path(__file__).resolve().parents[1] / ".tools" / f"ggml-{name}-q5_1.bin"
    staging = target.with_suffix(".chunks")
    staging.mkdir(parents=True, exist_ok=True)
    url = f"https://huggingface.co/ggerganov/whisper.cpp/resolve/main/{target.name}"

    def download(start):
        part = staging / str(start)
        end = min(start + CHUNK, size) - 1
        for attempt in range(5):
            offset = start + (part.stat().st_size if part.exists() else 0)
            if offset == end + 1:
                return part
            request = urllib.request.Request(url, headers={"Range": f"bytes={offset}-{end}"})
            try:
                with urllib.request.urlopen(request, timeout=45) as response:
                    if response.headers.get("Content-Range") != f"bytes {offset}-{end}/{size}":
                        raise ValueError("Server did not honor the requested byte range")
                    with part.open("ab") as output:
                        while data := response.read(16384):
                            output.write(data)
                if part.stat().st_size == end - start + 1:
                    return part
            except OSError:
                if attempt == 4:
                    raise
                time.sleep(2 ** attempt)
        raise IOError(f"Incomplete download at {start}")

    if target.exists():
        if hashlib.sha256(target.read_bytes()).hexdigest() != checksum:
            raise ValueError(f"Existing {target} failed verification")
        return target
    with ThreadPoolExecutor(workers) as pool:
        parts = list(pool.map(download, range(0, size, CHUNK)))
    digest = hashlib.sha256()
    partial = staging / "assembled"
    with partial.open("wb") as output:
        for part in parts:
            data = part.read_bytes()
            digest.update(data)
            output.write(data)
    if digest.hexdigest() != checksum:
        raise ValueError("SHA-256 mismatch. Discard staged chunks before retrying.")
    partial.rename(target)
    for part in parts:
        part.unlink()
    staging.rmdir()
    return target


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model", choices=MODELS)
    parser.add_argument("--workers", type=int, choices=range(1, 9), default=4)
    args = parser.parse_args()
    print(fetch(args.model, args.workers))

