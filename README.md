# VideoExplainer

**Turn any topic into a 1–2 minute Kurzgesagt-inspired illustrated cinema explainer with expressive narration, dynamic full-bleed visuals, frameless subtitles, and procedural synth sound design — with zero API billing.**

A clean-room, MIT-licensed portable Agent Skill (`SKILL.md` + Python audio/QA pipeline + Remotion Cinema Kit) compatible with **Antigravity (`agy`)**, **Claude Code**, **OpenAI Codex**, and **Gemini CLI**.

---

## What Makes v2 Different

- **Expressive Storyteller Voiceover (Zero Billing):**
  - Powered by **Kokoro-82M (`kokoro-onnx`)** with curated mathematical voice blends — default **`kurzgesagt`** (`bm_fable:0.55 + bm_george:0.45`, British science storyteller) — aligned to millisecond word timestamps via local **`faster-whisper`** (`tiny.en`), with `edge-tts` fallback and an optional ElevenLabs adapter.
- **Full-Bleed Illustrated Cinema (Zero PowerPoint Chrome):**
  - No slide titles, chapter bars, bullet boxes, or engineering grids. Every scene combines edge-to-edge flat-vector Kurzgesagt backdrops, continuous `CinemaStage` virtual camera moves (zoom, pan, shake, flash), `AtmosphereLayer` parallax bokeh & 4-point sparkles, expressive blinking vector actors (`KurzgesagtActors`), and frameless minimal subtitles (`CinemaCaptions`).
- **Dreamy Kurzgesagt-Style Synth Soundtrack:**
  - Pure NumPy synthesis generates warm synth chord progressions (`F#m9 → Dmaj7 → Aadd9 → E6`) with stereo twinkling arpeggio plucks and cinematic SFX (`supernova_boom`, `sparkle`, `warp_hum`, `whoosh`, `impact`), sidechain-ducked under narration and mastered to `-14 LUFS`.
- **Wonder-First Storytelling:**
  - Scripts prioritize awe, visceral scale comparisons, and playful metaphors over dry textbook lectures.

---

## Installation

```bash
npx skills add ProtatoCode/video-explainer
```

Or clone and bootstrap dependencies (cached cleanly under `~/.cache/video-explainer`):

```bash
git clone https://github.com/ProtatoCode/video-explainer.git
bash video-explainer/skills/video-explainer/scripts/setup.sh
```

---

## Repository Structure

```text
video-explainer/
├── skills/video-explainer/
│   ├── SKILL.md                             # v2 Kurzgesagt Illustrated Cinema runbook
│   ├── references/
│   │   ├── storytelling-and-pacing.md       # Wonder-first beat arc & metaphor rules
│   │   ├── motion-and-drawing-kit.md        # CinemaStage, Actors, Atmosphere, Captions
│   │   └── visual-qa-checklist.md           # PowerPoint Smell Test + FFmpeg audit
│   ├── scripts/
│   │   ├── setup.sh                         # Installs ffmpeg, espeak-ng, Kokoro-82M, Whisper & Remotion
│   │   ├── synthesize_audio.py              # Kokoro-82M + faster-whisper alignment + .srt
│   │   ├── build_soundtrack.py              # Kurzgesagt synth arp bed + SFX + -14 LUFS mix
│   │   └── qa_inspect.py                    # Single-browser contact sheet + MP4 audit
│   └── templates/remotion-starter/          # Full-bleed 16:9 & 9:16 Cinema starter kit
└── examples/
    └── how-black-holes-form/                # v2 Kurzgesagt-style black holes storyboard
```

---

## License & Notes

- **This repository & skill:** [MIT License](./LICENSE).
- **Kokoro-82M weights:** Apache 2.0.
- **Remotion rendering engine:** Uses the [Remotion License](https://github.com/remotion-dev/remotion/blob/main/LICENSE.md) (free for individuals and teams of up to 3 people).
