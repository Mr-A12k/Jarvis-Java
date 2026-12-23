import { apiHeaders } from "@/api";

export type SpeechLanguage = "auto" | "en" | "ta";

export async function transcribeLocalAudio(token: string, audio: Blob, signal: AbortSignal, language: SpeechLanguage = "auto"): Promise<string> {
  const wav = await toMono16kWav(audio);
  const response = await fetch("/api/v1/speech/transcribe?language=" + language, {
    method: "POST", headers: { ...apiHeaders(token), "Content-Type": "audio/wav" }, body: wav, signal,
  });
  if (!response.ok) {
    const body = await response.json().catch(() => ({}));
    throw new Error(body.detail ?? body.message ?? `Transcription failed (${response.status}).`);
  }
  const result = await response.json();
  return typeof result.text === "string" ? result.text.trim() : "";
}

export async function toMono16kWav(recording: Blob): Promise<Blob> {
  const AudioContextClass = window.AudioContext;
  const context = new AudioContextClass();
  try {
    const decoded = await context.decodeAudioData(await recording.arrayBuffer());
    const channels = Array.from({ length: decoded.numberOfChannels }, (_, i) => decoded.getChannelData(i));
    const inputLength = Math.min(...channels.map(channel => channel.length));
    const ratio = decoded.sampleRate / 16000;
    const outputLength = Math.ceil(inputLength / ratio);
    const mono = new Float32Array(inputLength);
    for (let i = 0; i < inputLength; i++) {
      let sum = 0;
      for (const channel of channels) sum += channel[i];
      mono[i] = sum / channels.length;
    }

    // Peak compensation helps quiet recordings while leaving digital silence untouched.
    let peak = 0;
    for (const sample of mono) peak = Math.max(peak, Math.abs(sample));
    const gain = peak > 1e-5 ? Math.min(4, 0.85 / peak) : 1;
    const cutoff = Math.min(1, 16000 / decoded.sampleRate) * 0.94;
    const radius = Math.min(64, Math.ceil(16 / cutoff));
    const pcm = new Int16Array(outputLength);
    for (let i = 0; i < outputLength; i++) {
      const position = i * ratio;
      const center = Math.floor(position);
      let weighted = 0;
      let weightSum = 0;
      const first = Math.max(0, center - radius + 1);
      const last = Math.min(inputLength - 1, center + radius);
      for (let j = first; j <= last; j++) {
        const distance = position - j;
        const scaled = cutoff * distance;
        const sinc = scaled === 0 ? 1 : Math.sin(Math.PI * scaled) / (Math.PI * scaled);
        const windowPosition = distance / radius;
        const window = 0.42 + 0.5 * Math.cos(Math.PI * windowPosition) + 0.08 * Math.cos(2 * Math.PI * windowPosition);
        const weight = cutoff * sinc * window;
        weighted += mono[j] * weight;
        weightSum += weight;
      }
      const value = Math.max(-1, Math.min(1, (weightSum ? weighted / weightSum : 0) * gain));
      pcm[i] = value < 0 ? value * 0x8000 : value * 0x7fff;
    }
    const wav = new ArrayBuffer(44 + pcm.length * 2);
    const view = new DataView(wav);
    const write = (offset: number, value: string) => [...value].forEach((char, i) => view.setUint8(offset + i, char.charCodeAt(0)));
    write(0, "RIFF"); view.setUint32(4, 36 + pcm.length * 2, true); write(8, "WAVE");
    write(12, "fmt "); view.setUint32(16, 16, true); view.setUint16(20, 1, true);
    view.setUint16(22, 1, true); view.setUint32(24, 16000, true); view.setUint32(28, 32000, true);
    view.setUint16(32, 2, true); view.setUint16(34, 16, true); write(36, "data");
    view.setUint32(40, pcm.length * 2, true);
    new Int16Array(wav, 44).set(pcm);
    return new Blob([wav], { type: "audio/wav" });
  } finally { await context.close(); }
}
