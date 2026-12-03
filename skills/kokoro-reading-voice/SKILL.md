---
name: kokoro-reading-voice
description: Generate free, local, expressive English narration and multi-speaker dialogue WAV audio plus SRT subtitles for educational reading videos using Kokoro TTS (28 US/UK male and female voices, offline, zero API cost). Use when creating voiceovers, turning English reading passages into videos, narrating lessons, or generating multi-character dialogue audio without paid TTS APIs.
---

# Kokoro Reading Voice

Free, offline English Text-to-Speech skill for turning reading passages into educational videos with natural pacing and multiple US/UK male and female voices.

## Setup (once per machine)

Requires **Python 3.10–3.12** (recommended in a dedicated `.venv`; newer versions like 3.14+ may lack `onnxruntime` wheels):

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate   |   macOS/Linux: source .venv/bin/activate
pip install kokoro-onnx soundfile
```

Models (`kokoro-v1.0.onnx` ~310 MB, `voices-v1.0.bin` ~27 MB) auto-download once into `~/.cache/kokoro-reading-voice/` (override with `KOKORO_CACHE_DIR`).

## Quick start

**Single voice (text or `.txt` file):**
```bash
python scripts/speak.py --text "Have you ever wondered why the sky is blue?" --voice am_michael --speed 0.95 --out intro.wav
```

**Multi-speaker reading video (recommended):**
Create `script.json` assigning distinct voices to the narrator and characters:
```json
[
  {"id": "01_narrator", "voice": "af_heart", "speed": 0.95, "text": "Today we meet two friends at the park.", "pause": 0.6},
  {"id": "02_tom", "voice": "am_puck", "speed": 1.0, "text": "Look up! That cloud looks like a dragon!", "pause": 0.4},
  {"id": "03_emma", "voice": "bf_emma", "speed": 0.95, "text": "Brilliant! Let's draw it before it floats away.", "pause": 0.5}
]
```
Run:
```bash
python scripts/speak.py --script script.json --out-dir output/voice
```
Produces per-line WAVs (`01_narrator.wav`, ...), one merged `full.wav`, `timeline.json` (exact start/end seconds per scene), and `subtitles.srt`.

## Workflow for reading videos

1. **Preserve lesson text** — keep the original reading passage accurate for students; split into 1–2 sentence beats for pacing.
2. **Cast varied voices** — pick from [VOICES.md](VOICES.md) (or run `python scripts/speak.py --list-voices`). Mix narrator + character voices, or alternate accents/genders across sections to keep students engaged.
3. **Shape expression with punctuation & speed** — use `?`, `!`, `,`, and `...` for natural intonation; use `speed` `0.85–0.95` for beginners/young learners and `0.95–1.05` for natural fluency.
4. **Render audio & sync video** — run `--script` and feed `full.wav` (or per-scene WAVs), `timeline.json`, and `subtitles.srt` into your video pipeline (FFmpeg, Remotion, CapCut, etc.).

## Recommended voices

| Role | US English | UK English |
|---|---|---|
| Warm female teacher / narrator | `af_heart`, `af_sarah` | `bf_emma`, `bf_isabella` |
| Lively / younger female | `af_bella`, `af_nova` | `bf_lily`, `bf_alice` |
| Warm male teacher / narrator | `am_michael`, `am_adam` | `bm_george`, `bm_lewis` |
| Expressive / younger male | `am_puck`, `am_fenrir` | `bm_fable`, `bm_daniel` |

Full 28-voice catalog and casting tips: [VOICES.md](VOICES.md).
