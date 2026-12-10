# Kurzgesagt Cinema Kit Reference

All components live in `src/kit/` and are imported from `"../kit"`.

## 1. Full-Bleed Cinema Framing & Subtitles

- **`CinemaStage`**: Edge-to-edge camera rig (`AbsoluteFill`). Zero headers, zero progress bars, zero slide chrome.
  - `backdropSrc`: Path inside `public/` (e.g., `"scenes/scene1.jpg"`), rendered full-bleed with subtle bottom-edge contrast fade for subtitles.
  - `zoomFrom`, `zoomTo`, `panX`, `panY`: Smooth continuous virtual camera drift/push/pull.
  - `shakeAtFrame`, `shakeDuration`, `shakeIntensity`: Visceral damped camera impact shake (ideal for collapse/explosion beats).
  - `flashAtFrame`, `flashDuration`, `flashColor`: Blinding flash burst synchronized to climax transitions.
- **`AtmosphereLayer`**: Multi-plane drifting bokeh orbs, cosmic dust motes, and twinkling 4-point Kurzgesagt diamond sparkles (`seed`, `inwardPull`, `driftSpeed`, `palette`).
- **`CinemaCaptions`**: Frameless, bold white sans-serif subtitles (`text-shadow` outline, NO pill box) paced in tight 3–5 word chunks (`combineTokensWithinMilliseconds: 1350`) with active spoken word illuminated in warm gold (`#FFE066`).
- **`WowCallout`**: Rare, frameless hero typography (`text`, `subtext`, `startFrame`, `endFrame`, `x`, `y`, `color`, `fontSize`) with spring pop-in and glowing shadow.

## 2. Kurzgesagt Illustrated Actors (`KurzgesagtActors.tsx`)

- **`ExpressiveFace`**: Glossy blinking cartoon eyes + rosy cheeks + animated eyebrows/mouth (`mood: "happy" | "curious" | "worried" | "amazed" | "intense"`). Drop directly onto stars, planets, cells, or molecules!
- **`KurzgesagtAstronaut`**: Floating flat-vector astronaut with reflective tinted visor, waving arm (`waveArm`), animated jetpack exhaust, and optional `stretchX` spaghettification.
- **`KurzgesagtSpaceship`**: Stylized purple-and-cyan rocket with animated thruster flame.
- **`KurzgesagtBlackHole`**: Stepped neon accretion disk (yellow → orange → magenta → violet) swirling around a pitch-black event horizon with gravitational lens rings.

## 3. Dynamic SVG Drawing Primitives

- **`DrawPath`**: Animates any SVG `<path d="..." />` stroke-by-stroke via `@remotion/paths` (`evolvePath`, `showTip`, `dashedAfterDraw`).
- **`RoughSketch`**: Deterministic `roughjs` sketch shapes (`seed` required) when sketchy chalk/pen annotations are wanted.
- **`findWordFrame(scene, "keyword", fallbackFrame)`**: Locks animations cleanly onto Whisper/Edge word timings.

## 4. Responsive `16:9` & `9:16` Rule

Use `const { width, height } = useVideoConfig(); const isVertical = width < 1200;` so scenes reposition actors gracefully inside `1080×1920` (stacked vertically, centered scale) while `CinemaStage` covers the full canvas.
