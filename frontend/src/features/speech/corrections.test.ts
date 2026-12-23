import { describe, expect, it } from "vitest";
import { corrections, type Utterance } from "./corrections";

function fixture() {
  const values = new Map<string, string>();
  return corrections({
    getItem: key => values.get(key) ?? null,
    setItem: (key, value) => { values.set(key, value); },
    removeItem: key => { values.delete(key); },
    clear: () => values.clear(),
    key: () => null,
    get length() { return values.size; },
  });
}

describe("opt-in speech corrections", () => {
  const utterance: Utterance = { language: "ta", heard: "கணினி நிலை" };
  it("keeps exact matches language-specific and allows clearing", () => {
    const store = fixture();
    expect(store.suggest(utterance)).toBeUndefined();
    store.save(utterance, "desktop status");
    expect(store.suggest({ ...utterance, heard: "கணினி   நிலை" })).toBe("desktop status");
    expect(store.suggest({ ...utterance, language: "auto" })).toBeUndefined();
    expect(store.suggest({ ...utterance, heard: "கணினி" })).toBeUndefined();
    store.clear();
    expect(store.suggest(utterance)).toBeUndefined();
  });
  it("limits stored commands and evicts the oldest entry", () => {
    const store = fixture();
    expect(() => store.save(utterance, "x".repeat(201))).toThrow();
    store.save(utterance, "oldest");
    for (let i = 0; i < 30; i++) store.save({ language: "en", heard: "phrase " + i }, "corrected");
    expect(store.suggest(utterance)).toBeUndefined();
  });
});
