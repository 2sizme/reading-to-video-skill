---
name: reading-to-video
description: End-to-end workflow to turn English reading passages into educational videos with researched visual styles, 3 selectable style previews, ambiguity clarification, free offline multi-voice narration (28 US/UK male and female Kokoro voices), per-scene visual inspection, and live full-video playback QA. Use when a user provides a reading passage, story, or English lesson and wants to produce a voiced educational video with custom graphics.
---

# Reading-to-Video Studio

Structured 5-phase pipeline for turning an English reading passage into a polished educational video using free offline multi-voice TTS and strict visual/playback QA.

## Hard Rules (Never Skip)

1. **Clarify before building** — never guess missing graphic, audience, or voice choices.
2. **3-preview approval gate** — always show 3 concrete style preview frames of Scene 1 and wait for the user's pick before rendering the full video.
3. **Audio locks timing** — generate multi-voice audio first so every scene duration matches real speech.
4. **Inspect every scene immediately** — after rendering Scene N, inspect Scene N right away and fix defects before creating Scene N+1.
5. **Live video playback QA (mandatory)** — never judge the finished video by reading code or looking at single static images alone. Scan every decoded frame AND open/watch live video playback to catch glitches, flickers, freezes, cut jumps, or audio desync.

## Setup (once per machine)

Requires **Python 3.10–3.12** (`.venv`) and **`ffmpeg` + `ffprobe`** on `PATH`:

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate   |   macOS/Linux: source .venv/bin/activate
pip install kokoro-onnx soundfile
```

Kokoro models (~337 MB) auto-download once into `~/.cache/kokoro-reading-voice/`.

## 5-Phase Workflow

### Phase 1 — Intake, Graphic Style Research & Clarification
1. Inspect the reading passage (age level, characters, tone, key scenes) and check installed visual tools (Remotion, Playwright/HTML+Canvas, FFmpeg, image-gen).
2. Research the requested graphic style (color theory, typography, framing, motion feel suitable for students).
3. Ask concise, targeted questions **only** for what is still ambiguous (e.g., aspect ratio `16:9` vs `9:16`, student age/speed, US vs UK accent & cast, subtitle style).

### Phase 2 — Send 3 Visual Style Previews (Approval Gate)
1. Render **3 distinct PNG preview frames** (`previews/style_A.png`, `style_B.png`, `style_C.png`) using the **real Scene 1** of the passage (not lorem ipsum).
2. Present all 3 previews with a 1-line rationale each (plus optional 5s voice samples if cast is undecided).
3. **STOP and wait** until the user chooses a style (or requests adjustments).

### Phase 3 — Cast & Generate Multi-Voice Audio
1. Keep lesson text faithful; cast varied voices (male/female, US/UK) from [VOICES.md](VOICES.md) into `script.json`.
2. Run:
   ```bash
   python scripts/speak.py --script script.json --out-dir build/voice
   ```
   Outputs per-scene WAVs, `full.wav`, `timeline.json`, and `subtitles.srt`.

### Phase 4 — Scene-by-Scene Production & Immediate Review
For **each scene `N`** one at a time:
1. Build and render `build/scenes/scene_NN.mp4` matching `timeline.json` duration.
2. Run immediate per-scene check:
   ```bash
   python scripts/qa_video.py --scene build/scenes/scene_NN.mp4 --out-dir build/qa/scene_NN
   ```
3. **Inspect the generated multi-frame strip (`strip.png`) and clip right away** (check text clipping, subtitle overlap, readability, style consistency, motion). Fix and re-render Scene N before starting Scene N+1.

### Phase 5 — Final Assembly & Live Playback Frame QA
1. Concatenate approved scenes with `build/voice/full.wav` (and styled subtitles if requested) into `output/final.mp4`.
2. Run full frame-stream audit and launch the live playback reviewer:
   ```bash
   python scripts/qa_video.py --final output/final.mp4 --timeline build/voice/timeline.json --out-dir build/qa/final --open
   ```
3. **Watch live playback directly** (play the actual `.mp4` / `review.html` and inspect both continuous motion + transition strips around every cut). Do not rely on source code or isolated screenshots. Fix any black flash, frozen frames, desync, or visual glitch and re-verify until clean.

## Reference Guides

- Detailed phase checklists, graphic-style options, and QA criteria: [WORKFLOW.md](WORKFLOW.md)
- Complete 28 US/UK male & female voice catalog and casting recipes: [VOICES.md](VOICES.md)
