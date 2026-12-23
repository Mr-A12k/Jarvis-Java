#!/usr/bin/env python3
"""Run whisper.cpp over audio files paired with <audio path>.txt references."""
import argparse
import unicodedata
import subprocess
import tempfile
import time
from pathlib import Path


def words(text):
    """Tokenize Unicode words, preserving letters, numbers, and combining marks.

    NFKC makes canonically equivalent Tamil spellings compare equally. Marks
    remain attached to their base letter, unlike ASCII-oriented word matching.
    """
    normalized = unicodedata.normalize("NFKC", text).casefold()
    tokens = []
    current = []
    for index, char in enumerate(normalized):
        category = unicodedata.category(char)
        if category[0] in ("L", "N") or (category[0] == "M" and current):
            current.append(char)
        elif char in ("'", "\u2019") and current and index + 1 < len(normalized):
            if unicodedata.category(normalized[index + 1])[0] in ("L", "N"):
                current.append("'")
        elif current:
            if current[-1] == "'":
                current.pop()
            if current:
                tokens.append("".join(current))
            current = []
    if current:
        if current[-1] == "'":
            current.pop()
        if current:
            tokens.append("".join(current))
    return tokens


def edit_distance(ref, hyp):
    row = list(range(len(hyp) + 1))
    for i, word in enumerate(ref, 1):
        nxt = [i]
        for j, candidate in enumerate(hyp, 1):
            nxt.append(min(nxt[-1] + 1, row[j] + 1, row[j - 1] + (word != candidate)))
        row = nxt
    return row[-1]


def characters(text):
    """Return normalized Unicode codepoints used for CER (punctuation ignored)."""
    normalized = unicodedata.normalize("NFKC", text).casefold()
    return [c for c in normalized if unicodedata.category(c)[0] in ("L", "N", "M")]


def select_language(reference, requested="auto"):
    """Choose a whisper language for one clip; mixed-script clips use auto."""
    if requested != "auto":
        return requested
    tamil = latin = 0
    for char in unicodedata.normalize("NFKC", reference):
        if unicodedata.category(char)[0] != "L":
            continue
        name = unicodedata.name(char, "")
        if "TAMIL" in name:
            tamil += 1
        elif "LATIN" in name:
            latin += 1
    if tamil and not latin:
        return "ta"
    if latin and not tamil:
        return "en"
    return "auto"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--binary", required=True)
    parser.add_argument("--model", required=True)
    parser.add_argument("--corpus", required=True)
    parser.add_argument("--language", default="auto", choices=("auto", "en", "ta"))
    args = parser.parse_args()
    corpus = Path(args.corpus)
    audios = sorted(p for p in corpus.rglob("*") if p.is_file() and not p.name.endswith(".txt"))
    if not audios:
        parser.error("corpus contains no audio files")
    word_errors = word_count = char_errors = char_count = 0
    total_time = total_bytes = 0.0
    clip_wer_sum = clip_cer_sum = 0.0
    matched = 0
    for audio in audios:
        reference_path = Path(str(audio) + ".txt")
        if not reference_path.exists():
            print("SKIP clip: missing reference")
            continue
        reference = reference_path.read_text(encoding="utf-8").strip()
        clip_language = select_language(reference, args.language)
        with tempfile.TemporaryDirectory(prefix="jarvis-bench-") as tmp:
            prefix = Path(tmp) / "hypothesis"
            start = time.perf_counter()
            subprocess.run([args.binary, "-m", args.model, "-f", str(audio), "-l", clip_language,
                            "-otxt", "-of", str(prefix), "-nt"], check=True, stdout=subprocess.DEVNULL)
            elapsed = time.perf_counter() - start
            hypothesis = Path(str(prefix) + ".txt").read_text(encoding="utf-8").strip()
        ref_words, hyp_words = words(reference), words(hypothesis)
        w_errors = edit_distance(ref_words, hyp_words)
        ref_chars, hyp_chars = characters(reference), characters(hypothesis)
        c_errors = edit_distance(ref_chars, hyp_chars)
        wer = w_errors / max(1, len(ref_words))
        cer = c_errors / max(1, len(ref_chars))
        print(f"clip {matched + 1}: lang={clip_language} {elapsed:.2f}s WER={wer:.3f} CER={cer:.3f}")
        word_errors += w_errors
        word_count += len(ref_words)
        char_errors += c_errors
        char_count += len(ref_chars)
        clip_wer_sum += wer
        clip_cer_sum += cer
        total_time += elapsed
        total_bytes += audio.stat().st_size
        matched += 1
    if not matched:
        parser.error("no audio files had matching references")
    print(f"TOTAL WER={word_errors / max(1, word_count):.3f} CER={char_errors / max(1, char_count):.3f} "
          f"| macro WER={clip_wer_sum / matched:.3f} CER={clip_cer_sum / matched:.3f} "
          f"| wall={total_time:.2f}s | bytes={int(total_bytes)}")


if __name__ == "__main__":
    main()
