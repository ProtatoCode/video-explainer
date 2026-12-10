---
name: video-explainer
description: >-
  Turn any topic into a 60–120 second narrated explainer video with modern
  editorial motion graphics, live SVG and Rough.js dynamic drawings, active-word
  captions, and procedural sound design — with zero API billing. Use when the
  user asks to create an explainer video, how-it-works video, concept walkthrough,
  animated STEM or product explainer, or narrated 16:9 / 9:16 video from a
  topic or brief.
---

# VideoExplainer

Produce a studio-grade **60–120s** narrated explainer video (`.mp4` + `.srt`) from any topic using **zero paid APIs** (`edge-tts` or offline `kokoro-onnx` for narration + word boundaries, NumPy/FFmpeg for procedural SFX and `-14 LUFS` auto-ducked audio, and Remotion + `@remotion/paths` + `roughjs` + `@remotion/captions` for deterministic motion graphics and dynamic drawings).

## Environment Bootstrap

Run once per machine (idempotent; caches `node_modules` and Python venv under `~/.cache/video-explainer` so the skill directory stays lightweight):

```bash
bash ./scripts/setup.sh
```

Always create new video projects in a working directory outside this skill folder (for example `/home/antigravity/video-projects/<slug>` or `./video-projects/<slug>`), never inside the skill directory itself.

---

## 6-Stage Pipeline

### Stage 1 — Narrative Architecture & Storyboard

Read [storytelling-and-pacing.md](./references/storytelling-and-pacing.md) before drafting. Lock three things first:
1. **One core thesis** (one sentence the viewer can repeat afterward).
2. **One visual metaphor** carried consistently across scenes.
3. **Word budget:** **150–260 spoken words** across **5–7 scenes** (~10–20s per scene) to land cleanly in **60–120 seconds**.

Choose a theme matched to topic tone:
- `editorial-paper` — light warm-paper editorial (economics, business, everyday tech, culture)
- `midnight-slate` — deep slate/navy luminous diagrams (space, physics, AI, security, systems)
- `studio-warm` — warm dark charcoal/amber studio (design, history, storytelling)

Author `storyboard.json` in the project directory:

```json
{
  "title": "Topic Title",
  "slug": "topic-slug",
  "theme": "midnight-slate",
  "aspectRatio": "16:9",
  "fps": 30,
  "voice": "en-US-AndrewMultilingualNeural",
  "scenes": [
    {
      "id": "hook",
      "chapter": "The Hook",
      "narration": "Crisp spoken lines written for the ear...",
      "sfx": [{ "onWord": "keyword", "type": "whoosh" }],
      "visualNotes": "What the motion graphics & dynamic drawing illustrate"
    }
  ]
}
```

### Stage 2 — Script & Storyboard Checkpoint (Skippable)

- **Default:** Present a compact scene-by-scene table (Scene, Duration target, Spoken Narration, Key Visual / Drawing) and pause for user sign-off before rendering.
- **Skip automatically** if the user explicitly asks for one-shot / autonomous generation or has already supplied an approved script.

### Stage 3 — Audio-First Synthesis & Word Timestamps

Synthesize narration **before** coding scenes so every animation cue locks onto measured spoken words (zero audio/visual drift):

```bash
~/.cache/video-explainer/venv/bin/python ./scripts/synthesize_audio.py \
  --storyboard <project>/storyboard.json \
  --out-dir <project>/audio
```

Outputs:
- `audio/narration.wav` (48kHz stereo concatenated narration with clean scene pauses)
- `audio/timing_manifest.json` (per-scene `startFrame`, `durationFrames`, `words[].localStartFrame`, resolved SFX frames)
- `audio/captions.json` (`@remotion/captions` `Caption[]` tokens with whitespace preserved)
- `audio/<slug>.srt` (balanced 1–2 line SubRip subtitles)

### Stage 4 — Procedural Sound Design & Mastering

Generate subtle procedural SFX (`whoosh`, `pop`, `draw`, `chime`, `impact`) and an optional auto-ducked ambient pad (`soft`, `cosmic`, or `none`) normalized to `-14 LUFS`:

```bash
~/.cache/video-explainer/venv/bin/python ./scripts/build_soundtrack.py \
  --narration <project>/audio/narration.wav \
  --manifest <project>/audio/timing_manifest.json \
  --out-dir <project>/audio \
  --ambient cosmic
```

### Stage 5 — Remotion Scene Authoring

1. Scaffold the project from `./templates/remotion-starter/` into `<project>/`:
   - Symlink `~/.cache/video-explainer/remotion-runtime/node_modules` -> `<project>/node_modules`.
   - Copy `audio/master_audio.mp3` -> `<project>/public/master_audio.mp3`.
   - Copy `audio/timing_manifest.json` and `audio/captions.json` -> `<project>/src/data/`.
2. Read [motion-and-drawing-kit.md](./references/motion-and-drawing-kit.md) and build dedicated scene components in `<project>/src/scenes/` using the starter primitives (`SceneFrame`, `DrawPath`, `RoughSketch`, `KineticTitle`, `AnimatedStat`, `AnimatedChart`, `FlowDiagram`, `WordCaptions`) plus custom topic-specific SVGs.
3. **Sync rules:**
   - Use sequential `<Sequence from={scene.startFrame} durationInFrames={scene.durationFrames}>` (never overlapping `TransitionSeries` that shorten duration and desync audio).
   - Anchor visual beats with `findWordFrame(scene, "keyword", fallbackFrame)`.
   - Keep all primary visuals strictly inside `SceneFrame`'s safe stage so top header pills and bottom captions never collide.
   - Support both `16:9` (1920×1080) and `9:16` (1080×1920) via `useVideoConfig().width < 1200`.

### Stage 6 — 2-Gate QA & Export

Read [visual-qa-checklist.md](./references/visual-qa-checklist.md) and run both gates before delivering:

1. **Typecheck:**
   ```bash
   npx tsc --noEmit
   ```
2. **Gate 1 (Contact Sheet + Vision Inspection):**
   ```bash
   ~/.cache/video-explainer/venv/bin/python ./scripts/qa_inspect.py contact-sheet \
     --project <project> \
     --composition <Composition16x9> \
     --manifest <project>/src/data/timing_manifest.json \
     --out <project>/qa_contact_sheet.png
   ```
   Inspect `qa_contact_sheet.png` visually for overlapping labels, clipped SVGs, caption collisions, or empty frames. Fix any issue and re-generate the contact sheet until clean. (Also spot-check a couple of `9x16` stills if vertical output is enabled.)
3. **Final Render:**
   ```bash
   npx remotion render <Composition16x9> <project>/out/<slug>.mp4 \
     --browser-executable=/usr/bin/google-chrome \
     --concurrency=2 \
     --gl=swangle \
     --codec=h264
   ```
4. **Gate 2 (Mechanical MP4 Audit):**
   ```bash
   ~/.cache/video-explainer/venv/bin/python ./scripts/qa_inspect.py audit-mp4 \
     --video <project>/out/<slug>.mp4 \
     --manifest <project>/src/data/timing_manifest.json \
     --out <project>/qa_report.json
   ```
   Confirm `"passed": true` (resolution, FPS, sync within 350ms, zero black/freeze segments, loudness near `-14 LUFS`).
