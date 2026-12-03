# Detailed Production & QA Workflow

This guide expands each phase of `SKILL.md` so the agent produces reliable, classroom-ready English reading videos without blind batching or skipped playback checks.

## Phase 1 — Graphic Style Research & Clarification

### What to research before proposing samples
1. Match the visual grammar to the teacher's request and student age:
   - **Primary / young learners:** Picture-book storybook, warm paper-cutout, friendly 2D vector illustration, large high-contrast captions, gentle bounce/pan motion.
   - **Middle / high school:** Editorial motion graphics, graphic-novel/comic panels, animated chalkboard/infographic, keyword highlights, crisp transitions.
   - **IELTS / exam reading:** Clean documentary explainer, split-screen visual + synchronized sentence highlight, calm color palette, distraction-free typography.
2. Check available local rendering tools before promising a visual pipeline:
   - **Motion graphics / vector / kinetic text:** Remotion (React), or HTML/CSS/SVG/Canvas captured cleanly via headless Chromium/Playwright + FFmpeg.
   - **Illustrated storytelling:** Configured local/API image generation (if the user has one) + layered parallax / subtle Ken Burns zoom + animated captions via FFmpeg/Remotion.
   - **Never** dump plain text onto blank boxes when the teacher asked for engaging graphics.

### Clarification checklist (ask ONLY what the user has not already specified)
Keep questions short and grouped in one message:
- **Aspect ratio:** `16:9` (projector / YouTube / classroom TV) or `9:16` (Shorts / TikTok / mobile)?
- **Student level & pacing:** Beginner/kids (`speed 0.85–0.92`, big highlighted keywords) or intermediate/advanced (`speed 0.95–1.02`)?
- **Voice cast & accent:** American, British, or mixed? Single narrator or Narrator + named characters?
- **Subtitles:** English full sentences, keyword karaoke highlight, bilingual (EN + VI), or none?
- **Graphic direction notes:** Any brand colors, characters' look, or references they like/dislike?

## Phase 2 — 3 Visual Style Previews (Mandatory Approval Gate)

Render **3 genuinely distinct** PNG frames (`1920x1080` or `1080x1920`) of the **actual Scene 1** (real opening sentence + real subtitle styling):
- `previews/style_A.png` — Faithful interpretation of the user's request.
- `previews/style_B.png` — Higher-energy / more illustrative or cinematic variation.
- `previews/style_C.png` — Ultra-clean, high-readability classroom variation.

Show all 3 images directly to the user with a brief comparison table (palette, typography, motion feel) and ask them to pick `A`, `B`, `C`, or mix elements (e.g., "colors of A + captions of C"). **Do not generate the remaining scenes until approved.**

## Phase 3 — Multi-Voice Script & Timing Lock

Create `build/script.json`:
```json
[
  {
    "id": "01_intro",
    "voice": "af_heart",
    "speed": 0.95,
    "pause": 0.55,
    "text": "Have you ever wondered why the sky looks blue?"
  },
  {
    "id": "02_student",
    "voice": "am_puck",
    "speed": 1.0,
    "pause": 0.45,
    "text": "Is it because it reflects the ocean?"
  },
  {
    "id": "03_teacher",
    "voice": "bm_george",
    "speed": 0.92,
    "pause": 0.6,
    "text": "Good guess! Actually, tiny air molecules scatter blue sunlight in every direction."
  }
]
```

Run:
```bash
python scripts/speak.py --script build/script.json --out-dir build/voice
```
Check `build/voice/timeline.json` to get the exact `duration_sec` and `start_sec`/`end_sec` for every scene. Keep audio **100% faithful** to the reading passage unless the user asked for an adaptation.

## Phase 4 — Scene-by-Scene Build & Immediate Inspection

Repeat for Scene `01`, `02`, ..., `N`:
1. Render `build/scenes/scene_NN.mp4` matching the scene's `duration_sec + pause` from `timeline.json`.
2. Immediately run:
   ```bash
   python scripts/qa_video.py --scene build/scenes/scene_NN.mp4 --out-dir build/qa/scene_NN
   ```
3. Open/inspect `build/qa/scene_NN/strip.png` (5 timestamps across the scene: start, 25%, 50%, 75%, end) AND `report.json`, and watch the scene clip if motion-heavy.
4. Verify **every item** before advancing to Scene `N+1`:
   - Zero cropped/clipped text or off-screen UI elements.
   - Subtitles stay inside safe margins (at least 8% from edges) with strong contrast.
   - Character/palette/font matches the user-approved preview from Phase 2.
   - Motion actually animates smoothly (not frozen or jittering).
   - No black frames at start/end of the scene.

If any defect appears, fix Scene `N` right now and re-run `qa_video.py --scene` before touching Scene `N+1`.

## Phase 5 — Final Assembly & Live Playback QA (No Shortcuts)

1. Assemble `output/final.mp4` combining all approved scenes + `build/voice/full.wav` (standard H.264 `yuv420p` + AAC audio so every Windows/macOS/mobile/browser player plays it cleanly).
2. Run the full frame-level audit and open the live HTML5 review player:
   ```bash
   python scripts/qa_video.py --final output/final.mp4 --timeline build/voice/timeline.json --out-dir build/qa/final --open
   ```
3. **Mandatory live playback verification (NOT code-only, NOT single-image-only):**
   - Inspect `build/qa/final/report.json` — verify `status == "PASS"`, zero unintended black flashes (`black_frames`), zero stuck/frozen segments (`freeze_segments`), and `av_sync_delta_sec <= 0.35`.
   - Inspect `build/qa/final/transitions.png` — shows frames right before, at, and right after every scene cut (`t-0.12s`, `t`, `t+0.12s`) to catch flash frames or broken transitions.
   - **Watch the actual rendered video live:**
     - If the agent has native video viewing (`read_file` on `.mp4` or multimodal video input), inspect `output/final.mp4` directly to review continuous motion + audio sync.
     - Open `build/qa/final/review.html` (automatically launched by `--open` via a local HTTP server or system player) so live playback can be scrubbed, played at `1x`/`0.5x`, and stepped frame-by-frame (`←` / `→`) with scene jump buttons.
4. Only deliver `output/final.mp4` once live playback and `report.json` are clean. Report any fix you made during QA and let the teacher preview the live player directly.
