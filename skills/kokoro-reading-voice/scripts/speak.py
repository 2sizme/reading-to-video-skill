#!/usr/bin/env python3
"""Local English TTS generator for educational reading videos (Kokoro ONNX)."""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import urllib.request
from pathlib import Path
from typing import Any

import numpy as np
import soundfile as sf
from kokoro_onnx import Kokoro

RELEASE_BASE = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0"
MODEL_FILE = "kokoro-v1.0.onnx"
VOICES_FILE = "voices-v1.0.bin"
DEFAULT_CACHE = Path.home() / ".cache" / "kokoro-reading-voice"
MAX_CHUNK_CHARS = 300


def cache_dir() -> Path:
    return Path(os.environ.get("KOKORO_CACHE_DIR", str(DEFAULT_CACHE))).expanduser()


def ensure_file(dest: Path, url: str) -> Path:
    if dest.exists() and dest.stat().st_size > 0:
        return dest
    dest.parent.mkdir(parents=True, exist_ok=True)
    part = dest.with_suffix(dest.suffix + ".part")
    print(f"Downloading {dest.name} to {dest.parent} ...", file=sys.stderr)
    urllib.request.urlretrieve(url, part)
    part.replace(dest)
    return dest


def load_kokoro() -> Kokoro:
    cdir = cache_dir()
    model_path = ensure_file(cdir / MODEL_FILE, f"{RELEASE_BASE}/{MODEL_FILE}")
    voices_path = ensure_file(cdir / VOICES_FILE, f"{RELEASE_BASE}/{VOICES_FILE}")
    return Kokoro(str(model_path), str(voices_path))


def lang_for_voice(voice: str) -> str:
    if voice.startswith(("bf_", "bm_")):
        return "en-gb"
    return "en-us"


def chunk_text(text: str, max_chars: int = MAX_CHUNK_CHARS) -> list[str]:
    """Split long passages on sentence boundaries to stay within Kokoro's phoneme limit."""
    cleaned = re.sub(r"\s+", " ", text).strip()
    if not cleaned:
        return []
    if len(cleaned) <= max_chars:
        return [cleaned]

    sentences = re.split(r"(?<=[.!?])\s+", cleaned)
    chunks: list[str] = []
    buf = ""
    for sent in sentences:
        if len(sent) > max_chars:
            # Fall back to comma/clause splitting for very long run-on sentences.
            if buf:
                chunks.append(buf)
                buf = ""
            parts = re.split(r"(?<=[,;:])\s+", sent)
            for part in parts:
                if len(buf) + len(part) + 1 <= max_chars:
                    buf = f"{buf} {part}".strip()
                else:
                    if buf:
                        chunks.append(buf)
                    buf = part
            continue

        if len(buf) + len(sent) + 1 <= max_chars:
            buf = f"{buf} {sent}".strip()
        else:
            if buf:
                chunks.append(buf)
            buf = sent
    if buf:
        chunks.append(buf)
    return chunks


def synth_text(kokoro: Kokoro, text: str, voice: str, speed: float) -> tuple[np.ndarray, int]:
    chunks = chunk_text(text)
    if not chunks:
        raise ValueError("Cannot synthesize empty text.")
    lang = lang_for_voice(voice)
    pieces: list[np.ndarray] = []
    sr = 24000
    for idx, chunk in enumerate(chunks):
        samples, sr = kokoro.create(chunk, voice=voice, speed=speed, lang=lang)
        pieces.append(np.asarray(samples, dtype=np.float32))
        if idx < len(chunks) - 1:
            pieces.append(np.zeros(int(sr * 0.25), dtype=np.float32))
    return np.concatenate(pieces), sr


def fmt_srt_time(seconds: float) -> str:
    ms = int(round(seconds * 1000))
    h, rem = divmod(ms, 3_600_000)
    m, rem = divmod(rem, 60_000)
    s, ms = divmod(rem, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def safe_stem(name: str, fallback: str) -> str:
    stem = re.sub(r"[^A-Za-z0-9_-]+", "_", name).strip("_")
    return stem or fallback


def validate_voice(kokoro: Kokoro, voice: str) -> None:
    available = set(kokoro.get_voices())
    if voice not in available:
        en_voices = sorted(v for v in available if v.startswith(("af_", "am_", "bf_", "bm_")))
        raise ValueError(f"Unknown voice '{voice}'. Available English voices: {', '.join(en_voices)}")


def run_script_mode(kokoro: Kokoro, script_path: Path, out_dir: Path, default_voice: str, default_speed: float) -> None:
    raw = json.loads(script_path.read_text(encoding="utf-8"))
    if not isinstance(raw, list) or not raw:
        raise ValueError("Script JSON must be a non-empty list of segment objects.")

    out_dir.mkdir(parents=True, exist_ok=True)
    merged: list[np.ndarray] = []
    timeline: list[dict[str, Any]] = []
    srt_lines: list[str] = []
    cursor = 0.0
    sr = 24000

    for idx, item in enumerate(raw, start=1):
        if not isinstance(item, dict) or "text" not in item:
            raise ValueError(f"Segment #{idx} must be an object containing a 'text' field.")
        text = str(item["text"]).strip()
        if not text:
            continue
        voice = str(item.get("voice", default_voice))
        speed = float(item.get("speed", default_speed))
        pause = max(0.0, float(item.get("pause", 0.45)))
        seg_id = safe_stem(str(item.get("id", f"{idx:02d}")), f"{idx:02d}")

        validate_voice(kokoro, voice)
        samples, sr = synth_text(kokoro, text, voice, speed)
        dur = len(samples) / sr

        wav_name = f"{seg_id}.wav"
        sf.write(out_dir / wav_name, samples, sr)

        start_sec = round(cursor, 3)
        end_sec = round(cursor + dur, 3)
        timeline.append(
            {
                "id": seg_id,
                "voice": voice,
                "lang": lang_for_voice(voice),
                "speed": speed,
                "file": wav_name,
                "start_sec": start_sec,
                "end_sec": end_sec,
                "duration_sec": round(dur, 3),
                "text": text,
            }
        )
        srt_lines.append(f"{len(timeline)}\n{fmt_srt_time(start_sec)} --> {fmt_srt_time(end_sec)}\n{text}\n")

        merged.append(samples)
        cursor += dur
        if pause > 0 and idx < len(raw):
            merged.append(np.zeros(int(sr * pause), dtype=np.float32))
            cursor += pause

    if not merged:
        raise ValueError("No non-empty segments found in script.")

    full_audio = np.concatenate(merged)
    sf.write(out_dir / "full.wav", full_audio, sr)
    (out_dir / "timeline.json").write_text(json.dumps(timeline, indent=2, ensure_ascii=False), encoding="utf-8")
    (out_dir / "subtitles.srt").write_text("\n".join(srt_lines), encoding="utf-8")
    print(f"Generated {len(timeline)} segments -> {out_dir / 'full.wav'} ({len(full_audio) / sr:.2f}s)")


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate local English TTS audio with Kokoro ONNX.")
    parser.add_argument("--list-voices", action="store_true", help="List available English voices and exit.")
    parser.add_argument("--text", help="Inline English text to synthesize.")
    parser.add_argument("--text-file", type=Path, help="Plain UTF-8 .txt file to synthesize.")
    parser.add_argument("--script", type=Path, help="Multi-speaker JSON script file.")
    parser.add_argument("--voice", default="af_heart", help="Voice ID (default: af_heart).")
    parser.add_argument("--speed", type=float, default=0.95, help="Speech speed multiplier (default: 0.95).")
    parser.add_argument("--out", type=Path, default=Path("output.wav"), help="Output WAV path (single-voice mode).")
    parser.add_argument("--out-dir", type=Path, default=Path("output_voice"), help="Output folder (script mode).")
    args = parser.parse_args()

    kokoro = load_kokoro()

    if args.list_voices:
        voices = sorted(v for v in kokoro.get_voices() if v.startswith(("af_", "am_", "bf_", "bm_")))
        for v in voices:
            print(f"{v}\t{lang_for_voice(v)}")
        return 0

    if args.script:
        run_script_mode(kokoro, args.script, args.out_dir, args.voice, args.speed)
        return 0

    text = args.text
    if args.text_file:
        text = args.text_file.read_text(encoding="utf-8")
    if not text:
        parser.error("Provide --text, --text-file, --script, or --list-voices.")

    validate_voice(kokoro, args.voice)
    samples, sr = synth_text(kokoro, text, args.voice, args.speed)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    sf.write(args.out, samples, sr)
    print(f"Saved {args.out} ({len(samples) / sr:.2f}s, voice={args.voice}, lang={lang_for_voice(args.voice)})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
