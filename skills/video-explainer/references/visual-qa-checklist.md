# Visual & Mechanical QA Checklist (v2 Illustrated Cinema)

Run both gates and pass the PowerPoint Smell Test before delivering.

## Gate 1 — Contact Sheet Inspection (`qa_inspect.py contact-sheet`)

Inspect `qa_contact_sheet.png` (and spot-check `9:16` stills if vertical output is enabled):

1. **PowerPoint Smell Test (CRITICAL):** Reject any frame with top chapter pills, slide numbers, numbered titles (`1. ...`), card borders, bullet lists, or engineering grids. Every frame must feel like a full-bleed animated film!
2. **Illustration & Atmosphere Richness:** Full-bleed layered backdrops, glowing rims, floating bokeh/sparkles, expressive animated actors, and unmistakable Kurzgesagt color saturation.
3. **Motion Progression:** Early (`25%`), mid (`55%`), and late (`85%`) frames within every scene must visibly evolve (camera push/pull, actors moving/reacting, shockwaves/rays drawing, faces changing mood).
4. **Frameless Subtitle Readability:** `CinemaCaptions` sits cleanly in the lower safe area (`bottom: 48px` on 16:9 / `bottom: 148px` on 9:16) with crisp shadow contrast against colorful art and zero actor overlap.
5. **Zero Clipping or Broken Art:** No cutoff `WowCallout` phrases, no unwanted AI-generated text inside backdrop art, no clipped SVG bounds (`overflow: "visible"`).

## Gate 2 — Mechanical Audit (`qa_inspect.py audit-mp4`)

`qa_report.json` must report `"passed": true`:
- Video & audio streams both present (`min(w, h) >= 720`, `max(w, h) >= 1280`, `30fps`).
- Duration synced within `±350ms` of `timing_manifest.json`.
- `blackSegments` empty (`blackdetect=d=0.6:pic_th=0.98:pix_th=0.04`).
- `freezeDurationsSec` empty (`freezedetect=n=-60dB:d=3.5`).
- Integrated loudness (`ebur128`) within `-17.5` to `-11.0 LUFS` (target `-14 LUFS`).

## Cloud CPU Render Flags

```bash
npx remotion render <CompositionId> out/video.mp4 \
  --concurrency=2 --x264-preset=veryfast --codec=h264
```
