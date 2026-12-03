#!/usr/bin/env python3
"""End-to-end smoke test: multi-voice Kokoro TTS + real MP4 render + QA pass & defect detection."""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
import soundfile as sf

SCRIPTS_DIR = Path(__file__).parent
SPEAK = SCRIPTS_DIR / "speak.py"
QA = SCRIPTS_DIR / "qa_video.py"
sys.path.insert(0, str(SCRIPTS_DIR))
import speak  # noqa: E402


def test_text_helpers() -> None:
    assert speak.lang_for_voice("af_heart") == "en-us"
    assert speak.lang_for_voice("am_michael") == "en-us"
    assert speak.lang_for_voice("bf_emma") == "en-gb"
    assert speak.lang_for_voice("bm_george") == "en-gb"
    assert speak.fmt_srt_time(65.432) == "00:01:05,432"

    long_text = " ".join(["This sentence stays clear for young readers."] * 10)
    chunks = speak.chunk_text(long_text, max_chars=120)
    assert len(chunks) >= 3 and all(len(c) <= 120 for c in chunks)


def test_voice_and_video_qa_pipeline() -> None:
    ffmpeg = shutil.which("ffmpeg")
    assert ffmpeg, "ffmpeg must be installed on PATH to run full QA test."

    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        script_json = root / "reading.json"
        voice_dir = root / "voice"
        segments = [
            {"id": "01_narrator", "voice": "af_heart", "speed": 0.95, "text": "Welcome to our short science story!", "pause": 0.35},
            {"id": "02_boy", "voice": "am_puck", "speed": 1.0, "text": "Why do stars twinkle at night?", "pause": 0.35},
            {"id": "03_teacher", "voice": "bm_george", "speed": 0.92, "text": "Earth's moving air bends their light!", "pause": 0.2},
        ]
        script_json.write_text(json.dumps(segments), encoding="utf-8")

        subprocess.run([sys.executable, str(SPEAK), "--script", str(script_json), "--out-dir", str(voice_dir)], check=True)

        full_wav = voice_dir / "full.wav"
        timeline_path = voice_dir / "timeline.json"
        data, sr = sf.read(full_wav)
        dur = len(data) / sr
        assert sr == 24000 and dur > 4.0 and np.max(np.abs(data)) > 0.01

        timeline = json.loads(timeline_path.read_text(encoding="utf-8"))
        assert len(timeline) == 3 and timeline[0]["lang"] == "en-us" and timeline[2]["lang"] == "en-gb"
        assert "-->" in (voice_dir / "subtitles.srt").read_text(encoding="utf-8")

        # 1. Render a clean animated test MP4 matching exact voice duration -> must PASS QA.
        clean_mp4 = root / "clean_final.mp4"
        subprocess.run([
            ffmpeg, "-hide_banner", "-loglevel", "error", "-y",
            "-f", "lavfi", "-i", f"testsrc2=size=1280x720:rate=24:duration={dur:.3f}",
            "-i", str(full_wav),
            "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", str(clean_mp4),
        ], check=True)

        scene_qa_dir = root / "qa_scene"
        subprocess.run([sys.executable, str(QA), "--scene", str(clean_mp4), "--out-dir", str(scene_qa_dir)], check=True)
        assert (scene_qa_dir / "strip.png").exists()
        assert json.loads((scene_qa_dir / "report.json").read_text(encoding="utf-8"))["status"] == "PASS"

        final_qa_dir = root / "qa_final"
        subprocess.run([
            sys.executable, str(QA), "--final", str(clean_mp4),
            "--timeline", str(timeline_path), "--out-dir", str(final_qa_dir),
        ], check=True)
        final_report = json.loads((final_qa_dir / "report.json").read_text(encoding="utf-8"))
        assert final_report["status"] == "PASS", f"Expected PASS, got {final_report}"
        assert (final_qa_dir / "contact_sheet.png").exists()
        assert (final_qa_dir / "transitions.png").exists()
        assert (final_qa_dir / "review.html").exists()

        # 2. Inject a 0.35s black flash mid-video -> qa_video.py MUST catch it and exit non-zero!
        glitch_mp4 = root / "glitch_black.mp4"
        subprocess.run([
            ffmpeg, "-hide_banner", "-loglevel", "error", "-y",
            "-f", "lavfi", "-i", f"testsrc2=size=1280x720:rate=24:duration={dur:.3f}",
            "-i", str(full_wav),
            "-vf", "drawbox=enable='between(t,1.5,1.85)':color=black@1:t=fill",
            "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", str(glitch_mp4),
        ], check=True)

        glitch_qa_dir = root / "qa_glitch"
        bad = subprocess.run([
            sys.executable, str(QA), "--final", str(glitch_mp4), "--out-dir", str(glitch_qa_dir),
        ])
        assert bad.returncode == 1, "qa_video.py failed to catch injected black-frame flash!"
        glitch_report = json.loads((glitch_qa_dir / "report.json").read_text(encoding="utf-8"))
        assert glitch_report["status"] == "FAIL" and len(glitch_report["defects"]["black_frames"]) >= 1


if __name__ == "__main__":
    test_text_helpers()
    test_voice_and_video_qa_pipeline()
    print("ALL END-TO-END SKILL TESTS PASSED")
