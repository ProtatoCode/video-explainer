# Motion & Dynamic Drawing Kit Reference

All reusable components live in `src/kit/` and are imported from `"../kit"`.

## 1. Layout & Audio Timing Helpers

- **`SceneFrame`**: Wraps every scene inside `<Sequence from={scene.startFrame} durationInFrames={scene.durationFrames}>`. Renders the subtle architectural grid, top chapter pill (`01 / 06 • Chapter`), segmented progress indicators, and enforces top/bottom safe padding so content stays clear of headers and captions.
- **`WordCaptions`**: Pass `captions` from `src/data/captions.json` and `theme`. Uses `@remotion/captions` (`createTikTokStyleCaptions`) to highlight the active spoken word in `theme.captionHighlight`.
- **`findWordFrame(scene, "keyword", fallbackFrame)`**: Returns the `localStartFrame` of the first word in `scene.words` matching `"keyword"`, keeping visual reveals pinned directly to narration.

## 2. Dynamic Drawing Primitives

### `<DrawPath />`
Animates any SVG `<path d="..." />` stroke-by-stroke using `@remotion/paths` (`evolvePath`).

- `d`: SVG path string.
- `startFrame` / `durationFrames`: Local scene frame window.
- `stroke`, `strokeWidth`, `fill`, `fillOpacity`: Stroke styling plus optional smooth fill fade-in during the final 30% of drawing.
- `showTip`, `tipColor`, `tipRadius`: Renders a luminous stylus dot tracking the exact drawing tip (`getPointAtLength`).
- `dashedAfterDraw`: Optional SVG `stroke-dasharray` string (e.g., `"10 8"`) applied cleanly once drawing finishes.

### `<RoughSketch />`
Deterministic `roughjs` generator wrapped around `DrawPath`. **Always pass a fixed numeric `seed`** so strokes never jitter between frames.

- `shape`: `"rect" | "circle" | "ellipse" | "line" | "underline" | "arrow" | "bracket"`
- Geometry props: `x`, `y`, `width`, `height`, `x2`, `y2`, `diameter`
- Style props: `stroke`, `strokeWidth`, `roughness`, `bowing`, `seed`, `showTip`

## 3. Editorial Motion Components

- **`<KineticTitle />`**: Eyebrow pill + spring-masked display headline + animated `RoughSketch` underline + optional subtitle. Props: `title`, `eyebrow`, `subtitle`, `theme`, `align` (`"left" | "center"`), `accentColor`, `underlineWidth`.
- **`<AnimatedStat />`**: Tabular-numeral counting KPI card with spring pop. Props: `value`, `suffix`, `prefix`, `decimals`, `label`, `sublabel`, `theme`, `startFrame`, `durationFrames`.
- **`<AnimatedChart />`**: Staggered horizontal comparison bars with animated value readouts. Props: `title`, `items` (`{ label, value, displayValue?, color?, highlight? }[]`), `maxValue`, `theme`, `startFrame`.
- **`<FlowDiagram />`**: Multi-step cards connected by `DrawPath` arrows. Use `direction={isVertical ? "vertical" : "horizontal"}` so `16:9` and `9:16` both look native.

## 4. Responsive Rule (`16:9` & `9:16`)

Read `const { width } = useVideoConfig(); const isVertical = width < 1200;` inside custom scenes:
- `16:9` (`1920×1080`): Prefer 2-column grids (`flexDirection: "row"`), generous side-by-side diagrams, SVG canvases up to `760×620`.
- `9:16` (`1080×1920`): Stack copy above visuals (`flexDirection: "column"`), keep card widths `<= 940px`, and verify captions at `bottom: 140px` never collide with the bottom of the diagram.
