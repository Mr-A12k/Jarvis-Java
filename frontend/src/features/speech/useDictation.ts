import { useEffect, useRef, useState } from "react";
import { transcribeLocalAudio, type SpeechLanguage } from "./transcribe";

type Phase = "idle" | "requesting" | "recording" | "transcribing";
const preference = "jarvis.dictation.language";

function preferredLanguage(): SpeechLanguage {
  try {
    const saved = localStorage.getItem(preference);
    if (saved === "ta" || saved === "en") return saved;
  } catch { /* Storage may be disabled. */ }
  return "auto";
}

export function useDictation(token: string, onTranscript: (text: string, language: SpeechLanguage) => void) {
  const [language, setLanguage] = useState(preferredLanguage);
  const [phase, setPhase] = useState<Phase>("idle");
  const [speechError, setError] = useState("");
  const active = useRef<AbortController | null>(null);
  const recorder = useRef<MediaRecorder | null>(null);
  const deliver = useRef(onTranscript);
  useEffect(() => { deliver.current = onTranscript; }, [onTranscript]);
  useEffect(() => () => active.current?.abort(), []);

  function chooseLanguage(value: SpeechLanguage) {
    setLanguage(value);
    try { localStorage.setItem(preference, value); } catch { /* Session only. */ }
  }

  async function handleDictation() {
    if (active.current) {
      if (recorder.current?.state === "recording") {
        recorder.current.stop();
        setPhase("transcribing");
      } else {
        active.current.abort();
        active.current = null;
        setPhase("idle");
      }
      return;
    }
    setError("");
    if (!navigator.mediaDevices?.getUserMedia || !window.MediaRecorder) {
      setError("Audio recording is unavailable in this browser.");
      return;
    }
    const controller = new AbortController();
    active.current = controller;
    const { signal } = controller;
    setPhase("requesting");
    let stream: MediaStream | undefined;
    try {
      stream = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: true, noiseSuppression: true } });
      if (signal.aborted) return;
      const capture = new MediaRecorder(stream);
      recorder.current = capture;
      const chunks: Blob[] = [];
      await new Promise<void>((resolve, reject) => {
        capture.ondataavailable = event => { if (event.data.size) chunks.push(event.data); };
        capture.onerror = () => reject(new Error("Recording failed. Check your microphone."));
        capture.onstop = () => resolve();
        capture.start();
        setPhase("recording");
        const stop = () => { if (capture.state === "recording") capture.stop(); };
        const timer = window.setTimeout(stop, 60_000);
        signal.addEventListener("abort", stop, { once: true });
        capture.addEventListener("stop", () => {
          window.clearTimeout(timer);
          signal.removeEventListener("abort", stop);
        }, { once: true });
      });
      stream.getTracks().forEach(track => track.stop());
      if (signal.aborted) return;
      if (!chunks.length) throw new Error("No audio recorded. Try again.");
      setPhase("transcribing");
      const clip = new Blob(chunks, { type: capture.mimeType });
      const text = await transcribeLocalAudio(token, clip, signal, language);
      if (signal.aborted) return;
      if (!text) throw new Error("No speech detected. Try choosing English or Tamil.");
      deliver.current(text, language);
    } catch (error) {
      if (!signal.aborted) setError(error instanceof Error ? error.message : "Dictation failed.");
    } finally {
      stream?.getTracks().forEach(track => track.stop());
      if (!signal.aborted && active.current === controller) {
        active.current = null;
        recorder.current = null;
        setPhase("idle");
      }
    }
  }
  return { language, chooseLanguage, phase, speechError, handleDictation };
}
