#!/usr/bin/env python3
"""Smoke test for speak.py: chunking, SRT formatting, and real multi-voice synthesis."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
import soundfile as sf

SCRIPT = Path(__file__).parent / "speak.py"
sys.path.insert(0, str(SCRIPT.parent))
import speak  # noqa: E402


def test_helpers() -> None:
    assert speak.lang_for_voice("af_heart") == "en-us"
    assert speak.lang_for_voice("am_michael") == "en-us"
    assert speak.lang_for_voice("bf_emma") == "en-gb"
    assert speak.lang_for_voice("bm_george") == "en-gb"
    assert speak.fmt_srt_time(65.432) == "00:01:05,432"

    long_text = " ".join(["Sentence number one is clear and short."] * 12)
    chunks = speak.chunk_text(long_text, max_chars=120)
    assert len(chunks) >= 3 and all(len(c) <= 120 for c in chunks)


def test_multi_voice_cli() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        script_json = tmp_path / "reading.json"
        out_dir = tmp_path / "out"
        segments = [
            {"id": "01_narrator", "voice": "af_heart", "speed": 0.95, "text": "Welcome to our short science story!", "pause": 0.4},
            {"id": "02_boy", "voice": "am_puck", "speed": 1.0, "text": "Why do stars twinkle at night?", "pause": 0.4},
            {"id": "03_teacher", "voice": "bm_george", "speed": 0.92, "text": "Because Earth's moving air bends their starlight!", "pause": 0.3},
        ]
        script_json.write_text(json.dumps(segments), encoding="utf-8")

        subprocess.run(
            [sys.executable, str(SCRIPT), "--script", str(script_json), "--out-dir", str(out_dir)],
            check=True,
        )

        for seg in segments:
            wav_path = out_dir / f"{seg['id']}.wav"
            assert wav_path.exists(), f"Missing {wav_path}"
            data, sr = sf.read(wav_path)
            assert sr == 24000 and len(data) > sr * 0.5 and np.max(np.abs(data)) > 0.01

        full_data, sr = sf.read(out_dir / "full.wav")
        assert len(full_data) / sr > 4.0

        timeline = json.loads((out_dir / "timeline.json").read_text(encoding="utf-8"))
        assert len(timeline) == 3
        assert timeline[0]["lang"] == "en-us" and timeline[2]["lang"] == "en-gb"
        assert timeline[0]["end_sec"] < timeline[1]["start_sec"] < timeline[2]["start_sec"]

        srt = (out_dir / "subtitles.srt").read_text(encoding="utf-8")
        assert "Why do stars twinkle at night?" in srt and "-->" in srt


if __name__ == "__main__":
    test_helpers()
    test_multi_voice_cli()
    print("ALL TESTS PASSED")
