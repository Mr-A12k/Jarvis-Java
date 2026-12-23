import type { SpeechLanguage } from "./transcribe";

export type Utterance = { language: SpeechLanguage; heard: string };
type Correction = Utterance & { replacement: string };
const key = "jarvis.dictation.corrections.v1";
const normalize = (text: string) => text.normalize("NFC").trim().replace(/\s+/gu, " ");

function matches(entry: Correction, input: Utterance) {
  return entry.language === input.language && normalize(entry.heard) === normalize(input.heard);
}

export function corrections(storage: Storage) {
  function read(): Correction[] {
    try {
      const data: unknown = JSON.parse(storage.getItem(key) ?? "[]");
      if (!Array.isArray(data)) return [];
      return data.filter(item => item && typeof item.heard === "string" &&
        typeof item.replacement === "string" && item.replacement.length <= 200 &&
        ["ta", "en", "auto"].includes(item.language)).slice(0, 30);
    } catch { return []; }
  }
  return {
    suggest(input: Utterance) {
      return read().find(item => matches(item, input))?.replacement;
    },
    save(input: Utterance, value: string) {
      const replacement = value.trim();
      if (!input.heard.trim() || input.heard.length > 200 || !replacement || replacement.length > 200)
        throw new RangeError("Only short commands can be saved.");
      const others = read().filter(item => !matches(item, input));
      storage.setItem(key, JSON.stringify([{ ...input, replacement }, ...others].slice(0, 30)));
    },
    clear() { storage.removeItem(key); },
  };
}
