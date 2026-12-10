# Visual & Mechanical QA Checklist

Never treat a video as complete just because `remotion render` exited 0. Run both gates and fix any defect before delivering.

## Gate 1 — Visual Contact Sheet Inspection (`qa_inspect.py contact-sheet`)

Inspect `qa_contact_sheet.png` (and spot-check `9:16` stills if targeting vertical) against every item below:

1. **Zero Overlaps:** No text labels overlap SVG strokes, arrows, cards, or adjacent labels.
2. **Caption Safe Zone:** Bottom caption pill (`WordCaptions`) sits cleanly below all scene illustrations (`y > 880` on 16:9, `y > 1480` on 9:16) with comfortable breathing room.
3. **Zero Clipping:** No `RoughSketch` borders, arrowheads, or chart labels clip against card edges or SVG `viewBox` bounds (always set `overflow: "visible"` on SVGs when strokes/tips approach edges).
4. **Legibility & Contrast:** Body labels `>= 18px`, headlines `>= 52px`, clear contrast against card surfaces and dark/light backgrounds.
5. **Visual Progression:** Early (`25%`), mid (`55%`), and late (`85%`) tiles within each scene visibly evolve — strokes draw in, charts grow, highlights shift with narration.
6. **Zero Dead Frames:** No empty stages, uninitialized fonts, or stuck animations.

## Gate 2 — Mechanical Audit (`qa_inspect.py audit-mp4`)

`qa_report.json` must report `"passed": true`:
- Video & audio streams both present.
- Resolution matches target (`1920×1080` or `1080×1920`) at expected FPS (`30`).
- Duration within `±350ms` of `timing_manifest.json`.
- `blackSegments` empty (no `>0.6s` accidental black screens).
- `freezeDurationsSec` empty (no `>3.5s` completely frozen frames).
- Integrated loudness (`ebur128`) within `-17.5` to `-11.0 LUFS` (target `-14 LUFS`).

## Linux Headless / Cloud CPU Render Flags

On headless Linux containers/VMs without GPU acceleration:
- Prefer Remotion's lightweight `chrome-headless-shell` (`npx remotion browser ensure`) and `--x264-preset=veryfast --codec=h264`.
- On 2-vCPU cloud VMs, if 1080p renders slowly, pass `--scale=0.666667` for crisp 1280×720 HD (~2.2× faster):

```bash
npx remotion render <CompositionId> out/video.mp4 \
  --concurrency=2 --x264-preset=veryfast --codec=h264
```

