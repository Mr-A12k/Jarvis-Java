import os
import sys
from pathlib import Path
import wave
import math
import struct
import time

os.environ["HF_HOME"] = r"C:\Users\Kabil\.cache\jarvis_studio"

def create_sample_wav(path: str):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    sample_rate = 24000
    duration = 3.5
    num_samples = int(sample_rate * duration)
    with wave.open(path, 'wb') as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        raw = bytearray()
        for i in range(num_samples):
            t = i / sample_rate
            # 180 Hz base tone with voice modulation
            f0 = 180.0 + 20.0 * math.sin(2 * math.pi * 2.0 * t)
            val = 0.5 * math.sin(2 * math.pi * f0 * t) + 0.25 * math.sin(4 * math.pi * f0 * t)
            # word cadence
            envelope = 0.5 * (1.0 - math.cos(2 * math.pi * (t % 0.4) / 0.4))
            sample_val = int(max(-32767, min(32767, val * envelope * 24000)))
            raw.extend(struct.pack('<h', sample_val))
        wf.writeframes(raw)
    print(f"[OK] Created reference sample at {path}")

def main():
    import torch
    print("Checking CUDA...")
    device = "cuda" if torch.cuda.is_available() else "cpu"
    print(f"Device: {device} ({torch.cuda.get_device_name(0) if torch.cuda.is_available() else 'CPU'})")

    sample_path = "data/media/samples/test_ref_voice.wav"
    create_sample_wav(sample_path)

    print("\n[STEP] Initializing F5-TTS...")
    from f5_tts.api import F5TTS
    start_time = time.time()
    tts = F5TTS(device=device)
    load_time = time.time() - start_time
    print(f"[OK] F5-TTS loaded in {load_time:.2f}s")

    test_text = "Jarvis Media Studio is now fully operational with high quality zero shot voice generation on your RTX 2050."
    print(f"\n[STEP] Synthesizing speech: '{test_text}'...")
    synth_start = time.time()
    wav, sr, _ = tts.infer(
        ref_file=sample_path,
        ref_text="",
        gen_text=test_text
    )
    synth_time = time.time() - synth_start

    out_path = "data/media/voices/test_generated_speech.wav"
    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    import soundfile as sf
    sf.write(out_path, wav, sr)
    duration = len(wav) / sr
    print(f"[SUCCESS] Voice generation complete in {synth_time:.2f}s!")
    print(f"Saved audio: {out_path} ({duration:.2f}s, sample rate: {sr}Hz)")

if __name__ == "__main__":
    main()
