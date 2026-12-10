---
name: video-explainer
description: >-
  Turn any topic into a 60–120 second narrated explainer video with Kurzgesagt-inspired
  full-bleed vector illustrations, dynamic camera motion, expressive animated actors,
  frameless minimal subtitles, expressive Kokoro-82M British storyteller narration,
  and procedural synth sound design — with zero API billing. Use when the user asks
  to create an explainer video, how-it-works video, concept walkthrough, animated STEM
  or product explainer, or narrated 16:9 / 9:16 video from a topic or brief.
---

# VideoExplainer

Turn any topic into a joyful, wonder-filled **60–120s** illustrated cinema explainer (`.mp4` + `.srt`) using **zero paid APIs** (`Kokoro-82M` storyteller blends + local `faster-whisper` word alignment, NumPy/FFmpeg Kurzgesagt-style synth soundtrack, and Remotion full-bleed `CinemaStage` animation).

## Core Visual Rule: Illustrated Cinema — NEVER PowerPoint

Reject slide-deck structure completely:
- **NO** top header pills, slide numbers (`01 / 06`), progress bars, numbered section titles (`1. Gravity vs Fusion`), bullet cards, or engineering grid lines.
- **YES** edge-to-edge full-bleed illustrated worlds (`CinemaStage`), continuous virtual camera motion (zoom, pan, impact shake, supernova flash), multi-plane floating bokeh & 4-point diamond sparkles (`AtmosphereLayer`), expressive blinking characters (`ExpressiveFace`, `KurzgesagtAstronaut`, `KurzgesagtSpaceship`), bold flat-vector color bands, rare frameless `WowCallout` hero typography, and frameless minimal bottom subtitles (`CinemaCaptions`).

## Environment Bootstrap

Run once per machine (idempotent; installs `ffmpeg`, `espeak-ng`, Python venv with `kokoro-onnx`, `faster-whisper`, `edge-tts`, Kokoro-82M weights, and cached Remotion runtime under `~/.cache/video-explainer`):

```bash
bash ./scripts/setup.sh
```

Always create new video projects outside this skill directory (for example `/home/antigravity/video-projects/<slug>`).

---

## 6-Stage Pipeline

### Stage 1 — Wonder-First Narrative & Storyboard

Read [storytelling-and-pacing.md](./references/storytelling-and-pacing.md) first. Cut dry textbook sub-topics; build around **awe, vivid scale comparisons, and playful metaphors**:
1. **One jaw-dropping hook** in the first 5 seconds.
2. **Simple human-scale analogies** (*size of a city*, *cosmic pressure cooker*, *light trapped forever*).
3. **Word budget:** **160–225 spoken words** across **5–6 cinematic beats** (~70–95s total).

Author `storyboard.json` in the project directory:

```json
{
  "title": "Topic Title",
  "slug": "topic-slug",
  "theme": "kurzgesagt-cosmos",
  "aspectRatio": "16:9",
  "fps": 30,
  "voice": "kurzgesagt",
  "scenes": [
    {
      "id": "hook",
      "chapter": "The Hook",
      "narration": "Conversational, wonder-filled narration written for the ear...",
      "sfx": [{ "onWord": "crushing", "type": "impact" }],
      "visualNotes": "Full-bleed Kurzgesagt scene + camera move + animated foreground actors"
    }
  ]
}
```

### Stage 2 — Script & Storyboard Checkpoint (Skippable)

- **Default:** Show a compact scene-by-scene table (Beat, Narration, Visual Metaphor / Camera Move) for approval before rendering.
- **Skip automatically** when the user asks for one-shot generation or already approved the direction.

### Stage 3 — Expressive Kokoro Voiceover & Whisper Alignment

Synthesize narration **before** scene coding so animations snap onto exact spoken words:

```bash
~/.cache/video-explainer/venv/bin/python ./scripts/synthesize_audio.py \
  --storyboard <project>/storyboard.json \
  --out-dir <project>/audio
```

Default `--engine auto` uses **Kokoro-82M** with preset `kurzgesagt` (`bm_fable:0.55+bm_george:0.45`, British storyteller blend) aligned via local `faster-whisper` (`tiny.en`), with `edge-tts` fallback and optional `--engine elevenlabs` (`ELEVENLABS_API_KEY`).

### Stage 4 — Kurzgesagt Synth Bed & Procedural SFX

```bash
~/.cache/video-explainer/venv/bin/python ./scripts/build_soundtrack.py \
  --narration <project>/audio/narration.wav \
  --manifest <project>/audio/timing_manifest.json \
  --out-dir <project>/audio \
  --ambient kurzgesagt
```

### Stage 5 — Hybrid Illustrated Cinema Authoring

1. Scaffold `<project>/` from `./templates/remotion-starter/`, symlink `~/.cache/video-explainer/remotion-runtime/node_modules` -> `<project>/node_modules`, copy `audio/master_audio.mp3` -> `<project>/public/master_audio.mp3`, and copy `timing_manifest.json` + `captions.json` -> `<project>/src/data/`.
2. **Scene Art Backdrops:** When your host agent has image generation (e.g., `generate_image`), create 5–6 cohesive full-bleed `16:9` flat-vector Kurzgesagt backdrop worlds (**strictly NO text, NO letters, NO UI, NO borders, clear focal zone**), inspect them visually, optimize to `public/scenes/scene1.jpg`..`scene6.jpg`, and pass `backdropSrc="scenes/scene1.jpg"` into `<CinemaStage />`. *(On CLI-only agents without image generation, build multi-layered SVG gradient nebula worlds directly inside `CinemaStage`.)*
3. Read [motion-and-drawing-kit.md](./references/motion-and-drawing-kit.md) and animate live foreground actors (`KurzgesagtActors`, `DrawPath`, `AtmosphereLayer`, `WowCallout`) synced to `findWordFrame(scene, "keyword", fallback)` with frameless `<CinemaCaptions />` and sequential `<Sequence>` timing.

### Stage 6 — 2-Gate QA & Export

Read [visual-qa-checklist.md](./references/visual-qa-checklist.md):

1. `npx tsc --noEmit`
2. **Gate 1 (Contact Sheet + PowerPoint Smell Test):**
   ```bash
   ~/.cache/video-explainer/venv/bin/python ./scripts/qa_inspect.py contact-sheet \
     --project <project> \
     --composition <Composition16x9> \
     --manifest <project>/src/data/timing_manifest.json \
     --out <project>/qa_contact_sheet.png
   ```
   Inspect `qa_contact_sheet.png` visually (plus `9x16` stills if enabled) to confirm full-bleed art, zero slide chrome, lively visual motion, and crisp subtitle legibility.
3. **Final Render:**
   ```bash
   npx remotion render <Composition16x9> <project>/out/<slug>.mp4 \
     --concurrency=2 --x264-preset=veryfast --codec=h264
   ```
4. **Gate 2 (Mechanical MP4 Audit):**
   ```bash
   ~/.cache/video-explainer/venv/bin/python ./scripts/qa_inspect.py audit-mp4 \
     --video <project>/out/<slug>.mp4 \
     --manifest <project>/src/data/timing_manifest.json \
     --out <project>/qa_report.json
   ```
   Confirm `"passed": true`.
