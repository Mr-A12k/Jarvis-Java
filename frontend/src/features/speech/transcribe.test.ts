import { afterEach, describe, expect, it, vi } from "vitest";
import { toMono16kWav } from "./transcribe";

async function convert(channels: Float32Array[], sampleRate: number) {
  class FakeAudioContext {
    async decodeAudioData() {
      return {
        numberOfChannels: channels.length,
        sampleRate,
        getChannelData: (index: number) => channels[index],
      } as AudioBuffer;
    }
    async close() {}
  }
  vi.stubGlobal("window", { AudioContext: FakeAudioContext });
  const blob = await toMono16kWav(new Blob([new Uint8Array([1])]));
  const bytes = await blob.arrayBuffer();
  const view = new DataView(bytes);
  return Array.from({ length: (bytes.byteLength - 44) / 2 }, (_, i) => view.getInt16(44 + i * 2, true) / 32768);
}

afterEach(() => vi.unstubAllGlobals());

describe("browser WAV conversion", () => {
  it("averages channels and boosts quiet speech within a safe cap", async () => {
    const left = new Float32Array(1600).fill(0.02);
    const right = new Float32Array(1600).fill(0.02);
    const samples = await convert([left, right], 16000);
    expect(samples.length).toBe(1600);
    expect(samples[800]).toBeGreaterThan(0.075);
    expect(samples[800]).toBeLessThan(0.09);
  });

  it("keeps digital silence at zero", async () => {
    const samples = await convert([new Float32Array(800)], 16000);
    expect(samples.every(sample => sample === 0)).toBe(true);
  });

  it("suppresses frequencies above the 16 kHz Nyquist limit", async () => {
    const sampleRate = 48000;
    const input = Float32Array.from({ length: sampleRate }, (_, i) => Math.sin(2 * Math.PI * 12000 * i / sampleRate));
    const samples = await convert([input], sampleRate);
    const interior = samples.slice(100, -100);
    const rms = Math.sqrt(interior.reduce((sum, sample) => sum + sample * sample, 0) / interior.length);
    expect(rms).toBeLessThan(0.03);
  });
});
