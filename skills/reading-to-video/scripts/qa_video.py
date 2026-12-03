#!/usr/bin/env python3
"""Frame-level video QA scanner and live HTML5 playback reviewer (FFmpeg/FFprobe)."""

from __future__ import annotations

import argparse
import html
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import webbrowser
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any


def require_tool(name: str) -> str:
    path = shutil.which(name)
    if not path:
        raise RuntimeError(f"'{name}' not found on PATH. Install FFmpeg first (e.g. winget install Gyan.FFmpeg / brew install ffmpeg).")
    return path


def run_cmd(cmd: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")


def parse_fps(raw: str) -> float:
    if "/" in raw:
        num, den = raw.split("/", 1)
        d = float(den)
        return round(float(num) / d, 3) if d else 0.0
    return round(float(raw), 3) if raw else 0.0


def probe_video(video: Path) -> dict[str, Any]:
    ffprobe = require_tool("ffprobe")
    res = run_cmd([
        ffprobe, "-v", "error", "-print_format", "json",
        "-show_format", "-show_streams", str(video),
    ])
    if res.returncode != 0:
        raise RuntimeError(f"ffprobe failed on {video}: {res.stderr.strip()}")
    data = json.loads(res.stdout)
    streams = data.get("streams", [])
    vstream = next((s for s in streams if s.get("codec_type") == "video"), None)
    astream = next((s for s in streams if s.get("codec_type") == "audio"), None)
    if not vstream:
        raise RuntimeError(f"No video stream found in {video}")

    fmt_dur = float(data.get("format", {}).get("duration") or 0.0)
    v_dur = float(vstream.get("duration") or fmt_dur)
    a_dur = float(astream.get("duration") or fmt_dur) if astream else 0.0

    return {
        "width": int(vstream.get("width", 0)),
        "height": int(vstream.get("height", 0)),
        "fps": parse_fps(vstream.get("avg_frame_rate") or vstream.get("r_frame_rate") or "0"),
        "video_codec": vstream.get("codec_name", ""),
        "pix_fmt": vstream.get("pix_fmt", ""),
        "video_duration_sec": round(v_dur, 3),
        "has_audio": astream is not None,
        "audio_codec": astream.get("codec_name", "") if astream else None,
        "audio_duration_sec": round(a_dur, 3) if astream else None,
        "av_sync_delta_sec": round(abs(v_dur - a_dur), 3) if astream else None,
    }


def scan_defects(video: Path, min_black_sec: float, max_freeze_sec: float) -> dict[str, Any]:
    """Decode every video frame to detect black flashes, frozen spans, and audio loudness."""
    ffmpeg = require_tool("ffmpeg")
    vf = f"blackdetect=d={min_black_sec}:pix_th=0.10,freezedetect=n=0.003:d={max_freeze_sec}"
    res = run_cmd([ffmpeg, "-hide_banner", "-i", str(video), "-vf", vf, "-af", "volumedetect", "-f", "null", "-"])
    # Retry video-only scan if input has no audio stream.
    if res.returncode != 0 and "matches no streams" in res.stderr:
        res = run_cmd([ffmpeg, "-hide_banner", "-i", str(video), "-vf", vf, "-an", "-f", "null", "-"])
    if res.returncode != 0:
        raise RuntimeError(f"ffmpeg scan failed: {res.stderr[-500:]}")

    log = res.stderr
    blacks: list[dict[str, float]] = []
    for m in re.finditer(r"black_start:([\d.]+)\s+black_end:([\d.]+)\s+black_duration:([\d.]+)", log):
        blacks.append({"start": round(float(m.group(1)), 3), "end": round(float(m.group(2)), 3), "duration": round(float(m.group(3)), 3)})

    freezes: list[dict[str, float]] = []
    cur_start: float | None = None
    for line in log.splitlines():
        ms = re.search(r"freeze_start:\s*([\d.]+)", line)
        if ms:
            cur_start = float(ms.group(1))
        me = re.search(r"freeze_end:\s*([\d.]+)", line)
        md = re.search(r"freeze_duration:\s*([\d.]+)", line)
        if me and md:
            freezes.append({
                "start": round(cur_start if cur_start is not None else float(me.group(1)) - float(md.group(1)), 3),
                "end": round(float(me.group(1)), 3),
                "duration": round(float(md.group(1)), 3),
            })
            cur_start = None

    mean_vol = re.search(r"mean_volume:\s*([-\d.]+)\s*dB", log)
    max_vol = re.search(r"max_volume:\s*([-\d.]+)\s*dB", log)
    return {
        "black_frames": blacks,
        "freeze_segments": freezes,
        "mean_volume_db": float(mean_vol.group(1)) if mean_vol else None,
        "max_volume_db": float(max_vol.group(1)) if max_vol else None,
    }


def extract_grid(video: Path, timestamps: list[float], out_png: Path, cols: int, thumb_w: int = 420) -> bool:
    if not timestamps:
        return False
    ffmpeg = require_tool("ffmpeg")
    out_png.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = Path(tmp)
        frames: list[Path] = []
        for idx, ts in enumerate(timestamps):
            frame_path = tmp_dir / f"f_{idx:04d}.png"
            t = max(0.0, ts)
            res = run_cmd([
                ffmpeg, "-hide_banner", "-loglevel", "error", "-y",
                "-ss", f"{t:.3f}", "-i", str(video),
                "-frames:v", "1", "-vf", f"scale={thumb_w}:-2", str(frame_path),
            ])
            if res.returncode == 0 and frame_path.exists():
                frames.append(frame_path)
        if not frames:
            return False

        # Normalize to sequential names for image2 tiling.
        seq_dir = tmp_dir / "seq"
        seq_dir.mkdir()
        for i, fp in enumerate(frames, start=1):
            shutil.copy2(fp, seq_dir / f"img_{i:04d}.png")

        rows = (len(frames) + cols - 1) // cols
        res = run_cmd([
            ffmpeg, "-hide_banner", "-loglevel", "error", "-y",
            "-i", str(seq_dir / "img_%04d.png"),
            "-filter_complex", f"tile={cols}x{rows}:padding=6:margin=6:color=0x18181b",
            "-frames:v", "1", str(out_png),
        ])
        return res.returncode == 0 and out_png.exists()


def build_review_html(video: Path, report: dict[str, Any], timeline: list[dict[str, Any]], out_html: Path) -> None:
    rel_video = os.path.relpath(video.resolve(), out_html.parent.resolve()).replace("\\", "/")
    status = report["status"]
    badge_color = {"PASS": "#16a34a", "WARN": "#d97706", "FAIL": "#dc2626"}.get(status, "#6b7280")
    issues_html = "".join(f"<li>{html.escape(i)}</li>" for i in report["issues"]) or "<li>No automatic frame or sync defects detected.</li>"
    timeline_json = json.dumps(timeline, ensure_ascii=False).replace("</", "<\\/")
    fps = report["probe"]["fps"] or 30.0

    doc = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8" />
<title>Video Live QA — {html.escape(video.name)}</title>
<style>
  body {{ margin:0; font-family: system-ui, sans-serif; background:#0f172a; color:#f8fafc; }}
  .wrap {{ max-width:1160px; margin:0 auto; padding:20px; display:grid; grid-template-columns:2fr 1fr; gap:20px; }}
  video {{ width:100%; border-radius:10px; background:#000; box-shadow:0 8px 24px rgba(0,0,0,.45); }}
  .bar {{ display:flex; flex-wrap:wrap; gap:8px; align-items:center; margin-top:10px; }}
  button, select {{ background:#1e293b; color:#f8fafc; border:1px solid #334155; border-radius:6px; padding:6px 10px; cursor:pointer; }}
  button:hover {{ background:#334155; }}
  .card {{ background:#1e293b; border-radius:10px; padding:14px; margin-bottom:14px; }}
  .badge {{ display:inline-block; padding:3px 10px; border-radius:999px; font-weight:700; background:{badge_color}; }}
  .scene {{ padding:8px; border-radius:6px; background:#0f172a; margin-bottom:8px; cursor:pointer; border-left:3px solid #38bdf8; }}
  .scene:hover {{ background:#172554; }}
  .meta {{ font-size:12px; color:#94a3b8; }}
  code {{ color:#7dd3fc; }}
  @media (max-width: 900px) {{ .wrap {{ grid-template-columns:1fr; }} }}
</style>
</head>
<body>
<div class="wrap">
  <div>
    <video id="vid" controls playsinline src="{html.escape(rel_video)}"></video>
    <div class="bar">
      <button onclick="step(-1)">&#9664; -1 Frame</button>
      <button onclick="toggle()">Play / Pause</button>
      <button onclick="step(1)">+1 Frame &#9654;</button>
      <select id="spd" onchange="vid.playbackRate=parseFloat(this.value)">
        <option value="0.5">0.5x (Slow QA)</option>
        <option value="1" selected>1.0x</option>
        <option value="1.5">1.5x</option>
      </select>
      <span id="tc" class="meta">0.000s | Frame 0</span>
    </div>
    <p class="meta">Shortcuts: <code>Space</code> Play/Pause &bull; <code>&larr;/&rarr;</code> Step 1 frame &bull; Watch continuous playback to verify motion, transitions, captions, and voice sync.</p>
  </div>
  <div>
    <div class="card">
      <div style="display:flex;justify-content:space-between;align-items:center;">
        <strong>Automated Frame Audit</strong>
        <span class="badge">{html.escape(status)}</span>
      </div>
      <p class="meta" style="margin:8px 0;">
        {report["probe"]["width"]}x{report["probe"]["height"]} @ {fps} fps &bull;
        Video {report["probe"]["video_duration_sec"]}s &bull;
        Audio {report["probe"]["audio_duration_sec"] or "none"}s
      </p>
      <ul style="margin:6px 0 0 18px;padding:0;font-size:13px;">{issues_html}</ul>
    </div>
    <div class="card">
      <strong>Scene Markers (click to jump)</strong>
      <div id="scenes" style="margin-top:10px;max-height:420px;overflow:auto;"></div>
    </div>
  </div>
</div>
<script>
const vid = document.getElementById("vid");
const tc = document.getElementById("tc");
const fps = {fps};
const timeline = {timeline_json};
function toggle() {{ vid.paused ? vid.play() : vid.pause(); }}
function step(dir) {{ vid.pause(); vid.currentTime = Math.max(0, vid.currentTime + dir / fps); }}
vid.addEventListener("timeupdate", () => {{
  tc.textContent = vid.currentTime.toFixed(3) + "s | Frame " + Math.round(vid.currentTime * fps);
}});
document.addEventListener("keydown", (e) => {{
  if (e.code === "Space") {{ e.preventDefault(); toggle(); }}
  if (e.code === "ArrowLeft") {{ e.preventDefault(); step(-1); }}
  if (e.code === "ArrowRight") {{ e.preventDefault(); step(1); }}
}});
const list = document.getElementById("scenes");
if (!timeline.length) {{
  list.innerHTML = '<p class="meta">No timeline.json provided.</p>';
}} else {{
  timeline.forEach((s) => {{
    const el = document.createElement("div");
    el.className = "scene";
    el.innerHTML = `<div><strong>${{s.id}}</strong> <span class="meta">[${{s.voice}}] ${{s.start_sec}}s - ${{s.end_sec}}s</span></div><div style="font-size:13px;margin-top:4px;">${{s.text}}</div>`;
    el.onclick = () => {{ vid.currentTime = s.start_sec; vid.play(); }};
    list.appendChild(el);
  }});
}}
</script>
</body>
</html>
"""
    out_html.write_text(doc, encoding="utf-8")


def evaluate(probe: dict[str, Any], defects: dict[str, Any], require_audio: bool, max_sync_delta: float) -> tuple[str, list[str]]:
    issues: list[str] = []
    fail = False

    if probe["width"] < 480 or probe["height"] < 480:
        issues.append(f"Low resolution: {probe['width']}x{probe['height']}")
        fail = True
    if probe["fps"] <= 0:
        issues.append("Invalid FPS (0).")
        fail = True
    if probe["pix_fmt"] and probe["pix_fmt"] != "yuv420p":
        issues.append(f"Pixel format '{probe['pix_fmt']}' may not play on some players (prefer yuv420p).")

    if require_audio:
        if not probe["has_audio"]:
            issues.append("Missing audio track in final video.")
            fail = True
        else:
            if probe["av_sync_delta_sec"] is not None and probe["av_sync_delta_sec"] > max_sync_delta:
                issues.append(f"Audio/video duration mismatch: {probe['av_sync_delta_sec']}s (limit {max_sync_delta}s).")
                fail = True
            if defects["max_volume_db"] is not None and defects["max_volume_db"] < -50.0:
                issues.append(f"Audio appears silent (max {defects['max_volume_db']} dB).")
                fail = True

    if defects["black_frames"]:
        issues.append(f"Detected {len(defects['black_frames'])} black-frame span(s): {defects['black_frames']}")
        fail = True
    if defects["freeze_segments"]:
        issues.append(f"Detected {len(defects['freeze_segments'])} frozen segment(s): {defects['freeze_segments']}")

    status = "FAIL" if fail else ("WARN" if issues else "PASS")
    return status, issues


def run_qa(
    video: Path,
    out_dir: Path,
    mode: str,
    timeline_path: Path | None,
    min_black_sec: float,
    max_freeze_sec: float,
    open_player: bool,
    serve_port: int | None,
) -> int:
    if not video.exists():
        raise FileNotFoundError(f"Video not found: {video}")
    out_dir.mkdir(parents=True, exist_ok=True)

    probe = probe_video(video)
    defects = scan_defects(video, min_black_sec=min_black_sec, max_freeze_sec=max_freeze_sec)
    status, issues = evaluate(probe, defects, require_audio=(mode == "final"), max_sync_delta=0.35)

    dur = max(probe["video_duration_sec"], 0.1)
    artifacts: dict[str, str] = {}

    if mode == "scene":
        stamps = [round(dur * r, 3) for r in (0.05, 0.25, 0.50, 0.75, 0.94)]
        strip = out_dir / "strip.png"
        if extract_grid(video, stamps, strip, cols=5, thumb_w=384):
            artifacts["strip"] = str(strip)
    else:
        step = max(1.0, dur / 12.0)
        stamps = [round(min(dur - 0.05, i * step + 0.1), 3) for i in range(int(dur / step) + 1)][:16]
        sheet = out_dir / "contact_sheet.png"
        if extract_grid(video, stamps, sheet, cols=4, thumb_w=420):
            artifacts["contact_sheet"] = str(sheet)

    timeline: list[dict[str, Any]] = []
    if timeline_path and timeline_path.exists():
        timeline = json.loads(timeline_path.read_text(encoding="utf-8"))
        cut_stamps: list[float] = []
        for seg in timeline[1:]:
            t = float(seg.get("start_sec", 0.0))
            cut_stamps.extend([max(0.0, t - 0.12), t, min(dur - 0.04, t + 0.12)])
        if cut_stamps:
            trans = out_dir / "transitions.png"
            if extract_grid(video, cut_stamps[:24], trans, cols=3, thumb_w=384):
                artifacts["transitions"] = str(trans)

    report = {
        "mode": mode,
        "video": str(video.resolve()),
        "status": status,
        "issues": issues,
        "probe": probe,
        "defects": defects,
        "artifacts": artifacts,
    }
    report_path = out_dir / "report.json"
    report_path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")

    if mode == "final" or open_player or serve_port is not None:
        review_html = out_dir / "review.html"
        build_review_html(video, report, timeline, review_html)
        artifacts["review_html"] = str(review_html)
        report_path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")

        if serve_port is not None:
            root = Path(os.path.commonpath([video.resolve().parent, review_html.resolve().parent]))
            rel_html = review_html.resolve().relative_to(root).as_posix()

            class Handler(SimpleHTTPRequestHandler):
                def __init__(self, *a: Any, **kw: Any) -> None:
                    super().__init__(*a, directory=str(root), **kw)

            server = ThreadingHTTPServer(("127.0.0.1", serve_port), Handler)
            url = f"http://127.0.0.1:{server.server_address[1]}/{rel_html}"
            print(f"Serving live video reviewer at {url} (Ctrl+C to stop)")
            if open_player:
                webbrowser.open(url)
            try:
                server.serve_forever()
            except KeyboardInterrupt:
                server.shutdown()
        elif open_player:
            webbrowser.open(review_html.resolve().as_uri())

    print(f"QA [{status}] {video.name} -> {report_path}")
    for issue in issues:
        print(f"  - {issue}")
    return 1 if status == "FAIL" else 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Inspect rendered video frames and launch live playback reviewer.")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--scene", type=Path, help="Single scene MP4 for immediate per-scene QA.")
    group.add_argument("--final", type=Path, help="Final assembled MP4 for full playback & transition QA.")
    parser.add_argument("--timeline", type=Path, help="Optional timeline.json from speak.py for cut-point inspection.")
    parser.add_argument("--out-dir", type=Path, required=True, help="Directory for QA report, strips, and review.html.")
    parser.add_argument("--min-black", type=float, default=0.08, help="Minimum black-frame duration in seconds (default: 0.08).")
    parser.add_argument("--max-freeze", type=float, default=3.0, help="Warn if frames stay frozen this many seconds (default: 3.0).")
    parser.add_argument("--open", action="store_true", help="Open live HTML5 video reviewer in default browser.")
    parser.add_argument("--serve", type=int, default=None, help="Serve reviewer on localhost port (0 for random port).")
    args = parser.parse_args()

    mode = "scene" if args.scene else "final"
    video = args.scene or args.final
    return run_qa(
        video=video,
        out_dir=args.out_dir,
        mode=mode,
        timeline_path=args.timeline,
        min_black_sec=args.min_black,
        max_freeze_sec=args.max_freeze,
        open_player=args.open,
        serve_port=args.serve,
    )


if __name__ == "__main__":
    raise SystemExit(main())
