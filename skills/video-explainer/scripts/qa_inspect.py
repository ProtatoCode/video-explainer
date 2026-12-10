#!/usr/bin/env python3
"""2-Gate Quality Assurance tool for VideoExplainer.

Subcommands:
  contact-sheet : Bundle once, reuse one Chrome instance, and render labeled
                  representative keyframes per scene into a 3-col PNG grid.
  audit-mp4     : Verify resolution, FPS, sync, black frames, freeze frames, and -14 LUFS loudness.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageFont

NODE_BATCH_SCRIPT = r"""
const fs = require("fs");
const path = require("path");

async function main() {
  const cfg = JSON.parse(fs.readFileSync(process.argv[2], "utf8"));
  const { bundle } = require(path.join(cfg.projectDir, "node_modules/@remotion/bundler"));
  const {
    openBrowser,
    selectComposition,
    renderStill,
  } = require(path.join(cfg.projectDir, "node_modules/@remotion/renderer"));

  const publicDir = path.join(cfg.projectDir, "public");
  const serveUrl = await bundle({
    entryPoint: path.join(cfg.projectDir, "src/index.ts"),
    rootDir: cfg.projectDir,
    publicDir: fs.existsSync(publicDir) ? publicDir : undefined,
    enableCaching: true,
  });

  const chromiumOptions =
    cfg.glBackend && cfg.glBackend !== "auto" ? { gl: cfg.glBackend } : {};

  const browser = await openBrowser("chrome", {
    browserExecutable: cfg.chrome || undefined,
    chromiumOptions,
    logLevel: "error",
  });

  const compCache = {};
  try {
    for (const job of cfg.jobs) {
      if (!compCache[job.composition]) {
        compCache[job.composition] = await selectComposition({
          serveUrl,
          id: job.composition,
          puppeteerInstance: browser,
          chromiumOptions,
          browserExecutable: cfg.chrome || undefined,
          logLevel: "error",
        });
      }
      await renderStill({
        composition: compCache[job.composition],
        serveUrl,
        output: job.output,
        frame: job.frame,
        imageFormat: "png",
        puppeteerInstance: browser,
        chromiumOptions,
        browserExecutable: cfg.chrome || undefined,
        logLevel: "error",
        overwrite: true,
      });
    }
  } finally {
    await browser.close({ silent: true });
    if (fs.existsSync(serveUrl)) {
      fs.rmSync(serveUrl, { recursive: true, force: true });
    }
  }
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
"""


def find_chrome_executable() -> str | None:
    env_chrome = os.environ.get("CHROME_EXECUTABLE")
    if env_chrome and Path(env_chrome).exists():
        return env_chrome
    for candidate in [
        "/usr/bin/google-chrome",
        "/usr/bin/chromium",
        "/usr/bin/chromium-browser",
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    ]:
        if Path(candidate).exists():
            return candidate
    for name in ["google-chrome", "chromium", "chromium-browser"]:
        found = shutil.which(name)
        if found:
            return found
    return None


def pick_scene_frames(manifest: dict[str, Any]) -> list[dict[str, Any]]:
    picks: list[dict[str, Any]] = []
    fps = int(manifest.get("fps", 30))
    total_frames = int(manifest.get("totalFrames", 1))
    for scene in manifest.get("scenes", []):
        start = int(scene["startFrame"])
        dur = max(1, int(scene["durationFrames"]))
        end = min(total_frames - 1, start + dur - 1)
        # Sample 25%, 55%, 85% through the scene (avoiding boundary fades)
        for frac, tag in [(0.25, "early"), (0.55, "mid"), (0.85, "late")]:
            frame = start + int(round(dur * frac))
            frame = max(start + min(6, dur // 4), min(end - min(4, dur // 5), frame))
            frame = max(0, min(total_frames - 1, frame))
            picks.append(
                {
                    "sceneId": scene["id"],
                    "chapter": scene.get("chapter", scene["id"]),
                    "tag": tag,
                    "frame": frame,
                    "timeSec": round(frame / fps, 2),
                }
            )
    return picks


def build_contact_sheet(
    project_dir: Path,
    composition: str,
    manifest_path: Path,
    out_path: Path,
    gl_backend: str,
    extra_stills: list[str] | None = None,
) -> None:
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    picks = pick_scene_frames(manifest)
    if not picks:
        raise ValueError("No scenes found in timing_manifest.json")

    chrome = find_chrome_executable()
    out_path.parent.mkdir(parents=True, exist_ok=True)

    tiles: list[tuple[dict[str, Any], Image.Image]] = []
    with tempfile.TemporaryDirectory(prefix="ve_qa_") as tmpdir:
        tmp = Path(tmpdir)
        jobs: list[dict[str, Any]] = []
        tile_paths: list[Path] = []
        for idx, pick in enumerate(picks):
            tile_file = tmp / f"tile_{idx:03d}.png"
            tile_paths.append(tile_file)
            jobs.append(
                {
                    "composition": composition,
                    "frame": pick["frame"],
                    "output": str(tile_file),
                }
            )

        for spec in extra_stills or []:
            comp_id, frame_str, dest_path = spec.split(":", 2)
            dest = Path(dest_path).resolve()
            dest.parent.mkdir(parents=True, exist_ok=True)
            jobs.append(
                {
                    "composition": comp_id,
                    "frame": int(frame_str),
                    "output": str(dest),
                }
            )

        cfg_file = tmp / "render_jobs.json"
        script_file = tmp / "render_batch.cjs"
        cfg_file.write_text(
            json.dumps(
                {
                    "projectDir": str(project_dir),
                    "chrome": chrome,
                    "glBackend": gl_backend,
                    "jobs": jobs,
                }
            ),
            encoding="utf-8",
        )
        script_file.write_text(NODE_BATCH_SCRIPT, encoding="utf-8")

        res = subprocess.run(
            ["node", str(script_file), str(cfg_file)],
            cwd=str(project_dir),
            capture_output=True,
            text=True,
        )
        if res.returncode != 0:
            raise RuntimeError(
                f"Batch still rendering failed:\n{res.stdout}\n{res.stderr}"
            )

        for pick, tile_file in zip(picks, tile_paths):
            with Image.open(tile_file) as im:
                tiles.append((pick, im.convert("RGB")))

    cols = 3
    rows = (len(tiles) + cols - 1) // cols
    sample_w, sample_h = tiles[0][1].size
    tile_w = 640
    tile_h = int(round(tile_w * (sample_h / sample_w)))
    label_h = 34
    pad = 14
    header_h = 56

    sheet_w = pad + cols * (tile_w + pad)
    sheet_h = header_h + pad + rows * (tile_h + label_h + pad)
    sheet = Image.new("RGB", (sheet_w, sheet_h), (14, 17, 23))
    draw = ImageDraw.Draw(sheet)

    try:
        font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 16)
        title_font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 22)
    except OSError:
        font = ImageFont.load_default()
        title_font = font

    title = f"VideoExplainer QA Contact Sheet — {composition} ({len(tiles)} keyframes)"
    draw.text((pad, 16), title, fill=(241, 245, 249), font=title_font)

    for idx, (pick, img) in enumerate(tiles):
        r = idx // cols
        c = idx % cols
        x = pad + c * (tile_w + pad)
        y = header_h + pad + r * (tile_h + label_h + pad)
        resized = img.resize((tile_w, tile_h), Image.Resampling.LANCZOS)
        sheet.paste(resized, (x, y))
        draw.rectangle([x, y + tile_h, x + tile_w, y + tile_h + label_h], fill=(24, 30, 41))
        draw.rectangle([x, y, x + tile_w, y + tile_h + label_h], outline=(51, 65, 85), width=1)
        label = f"{pick['sceneId']} [{pick['tag']}] | f={pick['frame']} ({pick['timeSec']}s)"
        draw.text((x + 10, y + tile_h + 8), label, fill=(226, 232, 240), font=font)

    sheet.save(out_path, format="PNG", optimize=True)
    print(f"Saved QA contact sheet ({len(tiles)} frames) -> {out_path}")


def run_cmd(cmd: list[str]) -> tuple[int, str, str]:
    res = subprocess.run(cmd, capture_output=True, text=True)
    return res.returncode, res.stdout, res.stderr


def audit_mp4(video_path: Path, manifest_path: Path, out_report: Path) -> bool:
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    expected_ms = int(manifest.get("totalDurationMs", 0))
    expected_fps = int(manifest.get("fps", 30))

    # 1. ffprobe stream inspection
    code, stdout, stderr = run_cmd(
        [
            "ffprobe",
            "-v",
            "quiet",
            "-print_format",
            "json",
            "-show_format",
            "-show_streams",
            str(video_path),
        ]
    )
    if code != 0:
        raise RuntimeError(f"ffprobe failed: {stderr}")
    probe = json.loads(stdout)
    streams = probe.get("streams", [])
    v_stream = next((s for s in streams if s.get("codec_type") == "video"), None)
    a_stream = next((s for s in streams if s.get("codec_type") == "audio"), None)

    duration_sec = float(probe.get("format", {}).get("duration", 0.0))
    duration_ms = int(round(duration_sec * 1000))
    duration_diff_ms = abs(duration_ms - expected_ms)

    width = int(v_stream.get("width", 0)) if v_stream else 0
    height = int(v_stream.get("height", 0)) if v_stream else 0
    r_frame_rate = v_stream.get("r_frame_rate", "0/1") if v_stream else "0/1"
    num, den = (int(x) for x in r_frame_rate.split("/"))
    actual_fps = round(num / max(1, den), 2)

    # 2. blackdetect & freezedetect
    _, _, b_err = run_cmd(
        [
            "ffmpeg",
            "-i",
            str(video_path),
            "-vf",
            "blackdetect=d=0.6:pic_th=0.98:pix_th=0.04,freezedetect=n=-60dB:d=3.5",
            "-an",
            "-f",
            "null",
            "-",
        ]
    )
    black_segments = re.findall(
        r"black_start:([0-9.]+)\s+black_end:([0-9.]+)\s+black_duration:([0-9.]+)", b_err
    )
    freeze_segments = re.findall(r"freeze_duration:\s*([0-9.]+)", b_err)

    # 3. Loudness check via ebur128
    integrated_lufs = None
    if a_stream is not None:
        _, _, a_err = run_cmd(
            [
                "ffmpeg",
                "-i",
                str(video_path),
                "-af",
                "ebur128=framelog=quiet",
                "-vn",
                "-f",
                "null",
                "-",
            ]
        )
        m_lufs = re.findall(r"I:\s*(-?[0-9.]+)\s+LUFS", a_err)
        if m_lufs:
            integrated_lufs = float(m_lufs[-1])

    checks = {
        "hasVideoStream": v_stream is not None,
        "hasAudioStream": a_stream is not None,
        "validResolution": min(width, height) >= 720 and max(width, height) >= 1280,
        "fpsMatches": abs(actual_fps - expected_fps) <= 0.5,
        "durationSyncedWithin350ms": duration_diff_ms <= 350,
        "noLongBlackSegments": len(black_segments) == 0,
        "noLongFreezeSegments": len(freeze_segments) == 0,
        "loudnessNearTarget": (integrated_lufs is not None and -17.5 <= integrated_lufs <= -11.0),
    }

    passed = all(checks.values())
    report = {
        "passed": passed,
        "video": str(video_path),
        "metrics": {
            "width": width,
            "height": height,
            "fps": actual_fps,
            "durationMs": duration_ms,
            "expectedDurationMs": expected_ms,
            "durationDiffMs": duration_diff_ms,
            "blackSegments": [
                {"start": float(s), "end": float(e), "duration": float(d)}
                for s, e, d in black_segments
            ],
            "freezeDurationsSec": [float(d) for d in freeze_segments],
            "integratedLufs": integrated_lufs,
        },
        "checks": checks,
    }

    out_report.parent.mkdir(parents=True, exist_ok=True)
    out_report.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    return passed


def main() -> int:
    parser = argparse.ArgumentParser(description="VideoExplainer 2-Gate QA inspection utility.")
    sub = parser.add_subparsers(dest="command", required=True)

    cs = sub.add_parser("contact-sheet", help="Render labeled scene keyframes into a PNG grid.")
    cs.add_argument("--project", required=True, help="Path to Remotion project root")
    cs.add_argument("--composition", required=True, help="Remotion composition ID")
    cs.add_argument("--manifest", required=True, help="Path to timing_manifest.json")
    cs.add_argument("--out", required=True, help="Output PNG path")
    cs.add_argument(
        "--gl",
        default="swangle",
        help="Remotion GL backend (swangle, angle, egl, swiftshader, auto). Default: swangle",
    )
    cs.add_argument(
        "--extra-still",
        action="append",
        default=[],
        help="Optional extra still in format CompositionId:frame:output.png (repeatable)",
    )

    au = sub.add_parser("audit-mp4", help="Run mechanical FFmpeg/FFprobe QA checks on final MP4.")
    au.add_argument("--video", required=True, help="Path to rendered MP4")
    au.add_argument("--manifest", required=True, help="Path to timing_manifest.json")
    au.add_argument("--out", required=True, help="Output JSON report path")

    args = parser.parse_args()
    if args.command == "contact-sheet":
        build_contact_sheet(
            project_dir=Path(args.project).resolve(),
            composition=args.composition,
            manifest_path=Path(args.manifest).resolve(),
            out_path=Path(args.out).resolve(),
            gl_backend=args.gl,
            extra_stills=args.extra_still,
        )
        return 0
    if args.command == "audit-mp4":
        passed = audit_mp4(
            video_path=Path(args.video).resolve(),
            manifest_path=Path(args.manifest).resolve(),
            out_report=Path(args.out).resolve(),
        )
        return 0 if passed else 1
    return 1


if __name__ == "__main__":
    sys.exit(main())
