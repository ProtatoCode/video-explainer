# VideoExplainer

**Turn any topic into a 1–2 minute narrated explainer video with editorial motion graphics, dynamic SVG & Rough.js drawings, active-word captions, and procedural sound design — with zero API billing.**

A clean-room, MIT-licensed portable Agent Skill (`SKILL.md` + Python pipeline + Remotion starter kit) compatible with **Antigravity (`agy`)**, **Claude Code**, **OpenAI Codex**, and **Gemini CLI**.

---

## Key Features

- **100% Zero API Billing:**
  - **Narration & Word Timings:** Uses `edge-tts` (free multilingual neural voices with native `WordBoundary` timestamps) out of the box, with optional local offline fallback (`kokoro-onnx` / `espeak-ng`).
  - **Procedural Sound Design:** Python + NumPy synthesizes subtle editorial SFX (`whoosh`, `pop`, `draw`, `chime`, `impact`) and an optional ambient bed, dynamically sidechain-ducked under speech and mastered to `-14 LUFS` via FFmpeg.
  - **Code-Rendered Visuals:** Every diagram, chart, spacetime grid, and hand-drawn sketch renders deterministically in code via Remotion, `@remotion/paths`, `roughjs`, and `@remotion/captions`.
- **Audio-First Sync (Zero Drift):** Narration is synthesized and measured per scene *first*; frame timings and visual reveal cues (`findWordFrame`) lock directly to exact spoken word timestamps.
- **16:9 & 9:16 Ready:** Built-in responsive safe-zone framing for YouTube/presentations (`1920×1080`) and Reels/Shorts/TikTok (`1080×1920`).
- **2-Gate Quality Assurance:** Automatically renders a multi-frame scene contact sheet for vision inspection and audits final MP4 sync, black frames, freeze frames, and `-14 LUFS` loudness.

---

## Architecture

```text
Topic ─▶ 1. Script & Storyboard ─▶ [Optional User Checkpoint]
                                            │
         4. Remotion Scene Build ◀─ 3. Procedural SFX/BGM ◀─ 2. Audio-First TTS + Word Timings
                    │
                    ▼
         5. 2-Gate QA (Contact-Sheet Vision Inspection + FFmpeg Audit)
                    │
                    ▼
         6. Final 1080p MP4 + .srt Subtitles
```

---

## Installation

### Antigravity / Claude Code / Codex / Gemini CLI

Install using `npx skills`:

```bash
npx skills add ProtatoCode/video-explainer
```

Or clone and point your agent's skills directory to `skills/video-explainer/`:

```bash
git clone https://github.com/ProtatoCode/video-explainer.git
bash video-explainer/skills/video-explainer/scripts/setup.sh
```

`setup.sh` installs `ffmpeg` (if missing), sets up an isolated Python venv at `~/.cache/video-explainer/venv` (`edge-tts`, `numpy`, `pillow`), and caches Remotion npm dependencies at `~/.cache/video-explainer/remotion-runtime`.

---

## Repository Structure

```text
video-explainer/
├── skills/video-explainer/
│   ├── SKILL.md                             # Core 6-stage agent runbook
│   ├── references/
│   │   ├── storytelling-and-pacing.md       # Narrative arc & 150-260 word budgets
│   │   ├── motion-and-drawing-kit.md        # DrawPath, RoughSketch, Diagrams, Captions API
│   │   └── visual-qa-checklist.md           # Contact-sheet & FFmpeg audit rubric
│   ├── scripts/
│   │   ├── setup.sh                         # Idempotent environment bootstrap
│   │   ├── synthesize_audio.py              # Audio-first TTS + word timings + .srt
│   │   ├── build_soundtrack.py              # Procedural SFX + -14 LUFS sidechain mix
│   │   └── qa_inspect.py                    # Keyframe contact sheet + MP4 audit
│   └── templates/remotion-starter/          # Pre-wired Remotion 16:9 & 9:16 starter kit
└── examples/
    └── how-black-holes-form/                # Example storyboard (6-scene STEM explainer)
```

---

## Example Prompt

> *"Use the `video-explainer` skill to make a 90-second 16:9 explainer video on how black holes form."*

---

## License & Notes

- **This repository & skill:** [MIT License](./LICENSE).
- **Remotion rendering engine:** Note that Remotion itself uses the [Remotion License](https://github.com/remotion-dev/remotion/blob/main/LICENSE.md) (free for individuals and teams of up to 3 people; companies of 4+ require a Remotion company license). The storyboard and `timing_manifest.json` outputs remain engine-agnostic.
