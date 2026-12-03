# Reading-to-Video Studio Skill

An Agent Skill (for Codex, Claude Code, Antigravity, etc.) that guides AI agents through a **structured 5-phase workflow** to turn English reading passages into voiced educational videos — with **free offline multi-voice narration** and **mandatory live-playback frame QA**.

## Workflow at a Glance

1. **Graphic Style Research & Clarification** — analyzes the reading passage, researches suitable visual styles, and asks concise questions on any ambiguous details (aspect ratio, student level, accent/cast, subtitles).
2. **3 Visual Style Previews (Approval Gate)** — renders 3 distinct PNG previews of the actual Scene 1 and waits for the user to choose before building the full video.
3. **Free Multi-Voice Narration (`scripts/speak.py`)** — offline Kokoro ONNX TTS with **28 English voices** (US & UK, male & female), generating per-scene WAVs, merged `full.wav`, `timeline.json`, and `subtitles.srt`.
4. **Scene-by-Scene Build & Immediate Inspection** — renders one scene at a time and immediately audits multi-frame strips via `scripts/qa_video.py --scene` to fix defects before moving to the next scene.
5. **Final Assembly & Live Playback QA (`scripts/qa_video.py --final --open`)** — scans every decoded frame for black flashes, freezes, and A/V desync, renders cut-transition strips, and launches a live HTML5 Video Reviewer (`review.html`) for real playback verification instead of trusting source code or single images.

## Install

```bash
npx skills add 2sizme/reading-to-video-skill -g -y
```

Or copy `skills/reading-to-video` into `~/.codex/skills/reading-to-video` (Codex) or `~/.agents/skills/reading-to-video`.

## Prerequisites

- **Python 3.10–3.12** with `kokoro-onnx` and `soundfile`:
  ```bash
  pip install kokoro-onnx soundfile
  ```
- **FFmpeg & FFprobe** on `PATH` (for video rendering & frame-level QA).

Kokoro v1.0 models (~337 MB) download automatically on first run into `~/.cache/kokoro-reading-voice/`.
