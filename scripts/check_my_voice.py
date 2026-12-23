"""Windows push-to-record accuracy check. Never executes or stores a transcript."""
import array
import os
from pathlib import Path
import queue
import re
import subprocess
import tempfile
import threading
import time
import tkinter as tk
from tkinter import ttk
import wave

from benchmark_speech import words, edit_distance

TOOLS = Path(__file__).resolve().parents[1] / ".tools"
CLI = Path(os.getenv("JARVIS_WHISPER_CPP", TOOLS / "whisper-b5907/Release/whisper-cli.exe"))
MODEL = Path(os.getenv("JARVIS_WHISPER_MODEL", TOOLS / "ggml-small-q5_1.bin"))
PROMPTS = [
    ("Tamil", "இன்று வானிலை எப்படி இருக்கிறது", "ta"),
    ("Tamil + English", "Chrome திறந்து Chennai weather search பண்ணு", "ta"),
    ("English", "Open the browser and search for local news", "en"),
]


def microphones():
    result = subprocess.run(["ffmpeg", "-hide_banner", "-list_devices", "true", "-f", "dshow",
                             "-i", "dummy"], capture_output=True, timeout=15,
                            creationflags=subprocess.CREATE_NO_WINDOW)
    return re.findall(r'"([^"]+)" \(audio\)', result.stderr.decode("utf-8", "replace"))


def score(reference, transcript):
    expected = words(reference)
    actual = words(transcript)
    return edit_distance(expected, actual), len(expected)


class VoiceCheck:
    def __init__(self, root, devices):
        self.root = root
        self.index = 0
        self.events = queue.Queue()
        self.cancel = threading.Event()
        self.worker = None
        self.process = None
        root.title("JARVIS  |  Local voice check")
        root.geometry("740x525")
        root.minsize(680, 500)
        root.configure(bg="#0b1522")
        root.protocol("WM_DELETE_WINDOW", self.close)
        root.after(100, self.poll)
        self.label("J A R V I S     /     VOICE CHECK", 11, "#65d8ca")
        self.title = self.label("", 17)
        self.device = ttk.Combobox(root, values=devices, state="readonly", width=58)
        self.device.current(0)
        self.device.pack(pady=7)
        self.phrase = self.label("", 17, "#aeebff")
        self.state = self.label("", 11)
        self.result = self.label("", 11, "#c5cfde")
        controls = tk.Frame(root, bg="#0b1522")
        controls.pack(pady=8)
        self.record = tk.Button(controls, text="Record  •  7 seconds", command=self.start,
                                bg="#65d8ca", fg="#0b1522", font=("Segoe UI", 11), padx=16, pady=7)
        self.record.pack(side="left", padx=6)
        self.next = ttk.Button(controls, text="Next", command=self.advance, state="disabled")
        self.next.pack(side="left", padx=6)
        ttk.Button(controls, text="Stop and close", command=self.close).pack(side="left", padx=6)
        self.label("Local only. Audio is deleted after scoring. No commands will run.\n"
                   "Only error counts and timings are reported to the terminal.", 10, "#95abc6")
        self.show()

    def label(self, text, size, color="#eef5ff"):
        label = tk.Label(self.root, text=text, wraplength=680, bg="#0b1522", fg=color,
                         font=("Nirmala UI", size))
        label.pack(padx=15, pady=6)
        return label

    def show(self):
        name, phrase, _ = PROMPTS[self.index]
        self.title.configure(text=f"{self.index + 1} / {len(PROMPTS)}    {name}")
        self.phrase.configure(text=phrase)
        self.state.configure(text="Click Record, then read the line when you see Speak now.")
        self.result.configure(text="")
        self.next.configure(text="Finish" if self.index == len(PROMPTS)-1 else "Next", state="disabled")

    def start(self):
        if self.worker and self.worker.is_alive():
            return
        self.record.configure(state="disabled")
        self.next.configure(state="disabled")
        self.device.configure(state="disabled")
        self.result.configure(text="")
        self.state.configure(text="Starting microphone…")
        self.worker = threading.Thread(target=self.run, args=(self.device.get(), self.index))
        self.worker.start()

    def command(self, args, seconds, recording=False):
        if self.cancel.is_set():
            raise InterruptedError()
        with subprocess.Popen(args, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                              stderr=subprocess.DEVNULL, creationflags=subprocess.CREATE_NO_WINDOW) as child:
            self.process = child
            if self.cancel.is_set():
                child.kill()
            timer = threading.Timer(seconds, child.kill)
            timer.start()
            try:
                if recording:
                    for line in child.stdout:
                        if line.startswith(b"out_time_us=") and line[12:].strip().isdigit():
                            elapsed = int(line[12:]) / 1_000_000
                            self.events.put(("state", f"Speak now   •   {max(0, 7-int(elapsed))} seconds left"))
                child.communicate()
                if child.returncode:
                    raise RuntimeError("Microphone or decoder unavailable. Check access and try again.")
            finally:
                timer.cancel()
                self.process = None

    def run(self, device, index):
        name, reference, forced = PROMPTS[index]
        try:
            with tempfile.TemporaryDirectory(prefix="jarvis-check-") as tmp:
                audio = Path(tmp) / "clip.wav"
                self.command(["ffmpeg", "-nostdin", "-loglevel", "error", "-progress", "pipe:1",
                              "-f", "dshow", "-i", "audio=" + device, "-t", "7", "-ar", "16000",
                              "-ac", "1", "-c:a", "pcm_s16le", str(audio)], 18, True)
                with wave.open(str(audio), "rb") as source:
                    samples = array.array("h", source.readframes(source.getnframes()))
                if sum(abs(sample) >= 64 for sample in samples) < 160:
                    raise RuntimeError("No signal detected. Select a microphone and try again.")
                results = []
                for lang in (forced, "auto"):
                    self.events.put(("state", f"Microphone off. Comparing local decoders ({lang})…"))
                    out = Path(tmp) / lang
                    start = time.monotonic()
                    self.command([str(CLI), "-m", str(MODEL), "-f", str(audio), "-l", lang,
                                  "-otxt", "-of", str(out), "-nt", "-np"], 175)
                    text = out.with_suffix(".txt").read_text(encoding="utf-8").strip()
                    errors, count = score(reference, text)
                    print(f"{name} mode={lang} errors={errors}/{count} seconds={time.monotonic()-start:.2f}", flush=True)
                    results.append(f"{lang}  ·  {errors}/{count} word errors   {text[:90]}")
            self.events.put(("done", "\n".join(results)))
        except (OSError, RuntimeError, wave.Error, ValueError) as error:
            self.events.put(("error", str(error) if isinstance(error, RuntimeError) else "Audio processing failed. Retry."))

    def poll(self):
        if self.cancel.is_set():
            if self.worker and self.worker.is_alive():
                self.root.after(100, self.poll)
            else:
                self.root.destroy()
            return
        while not self.events.empty():
            kind, value = self.events.get()
            if kind == "state":
                self.state.configure(text=value)
            else:
                self.record.configure(state="normal")
                self.device.configure(state="readonly")
                self.state.configure(text="Review the results, then click Next or Finish." if kind == "done" else value)
                if kind == "done":
                    self.result.configure(text=value)
                    self.next.configure(state="normal")
        self.root.after(100, self.poll)

    def advance(self):
        self.index += 1
        if self.index == len(PROMPTS):
            print("Voice check complete", flush=True)
            self.close()
        else:
            self.show()

    def close(self):
        self.cancel.set()
        self.root.withdraw()
        child = self.process
        if child and child.poll() is None:
            child.kill()


if __name__ == "__main__":
    if os.name != "nt" or not CLI.is_file() or not MODEL.is_file():
        raise SystemExit("Windows, whisper-cli and the multilingual model are required.")
    devices = microphones()
    if not devices:
        raise SystemExit("No Windows recording device found.")
    window = tk.Tk()
    VoiceCheck(window, devices)
    print("Waiting for user to click Record", flush=True)
    window.mainloop()
