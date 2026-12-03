# Kokoro Reading Voice Skill

An Agent Skill (for Codex, Claude Code, Antigravity, etc.) that generates **free, offline, multi-voice English narration** for educational reading videos using [Kokoro-82M](https://github.com/hexgrad/kokoro) via [`kokoro-onnx`](https://github.com/thewh1teagle/kokoro-onnx).

## Features

- **100% free & local** — no paid TTS API keys, runs smoothly on CPU.
- **28 English voices** — American (`en-us`) and British (`en-gb`), both **male and female** (teachers, storytellers, students/characters).
- **Multi-speaker video mode** — pass a JSON script with different voices per line and get:
  - Per-segment WAVs (`01_narrator.wav`, `02_tom.wav`, ...)
  - One combined `full.wav` with configurable pauses
  - `timeline.json` (exact start/end timestamps per scene)
  - `subtitles.srt` ready for FFmpeg / Remotion / CapCut

## Install

```bash
npx skills add 2sizme/kokoro-reading-voice-skill
```

Or copy `skills/kokoro-reading-voice` directly into `~/.codex/skills/` (Codex) or `~/.agents/skills/`.

## Prerequisites

Python 3.10–3.12 with `kokoro-onnx` and `soundfile`:

```bash
pip install kokoro-onnx soundfile
```

Models (~337 MB total) download automatically on first run into `~/.cache/kokoro-reading-voice/`.
