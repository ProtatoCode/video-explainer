export type ThemeName =
  | "kurzgesagt-cosmos"
  | "kurzgesagt-bio"
  | "editorial-paper"
  | "midnight-slate"
  | "studio-warm";

export type AspectPreset = "16:9" | "9:16";

export interface WordTiming {
  text: string;
  startMs: number;
  endMs: number;
  localStartMs: number;
  localEndMs: number;
  localStartFrame: number;
  globalStartFrame: number;
}

export interface ResolvedSfx {
  timeMs: number;
  frame: number;
  type:
    | "whoosh"
    | "pop"
    | "draw"
    | "chime"
    | "impact"
    | "sparkle"
    | "supernova_boom"
    | "warp_hum"
    | string;
}

export interface SceneTiming {
  id: string;
  chapter: string;
  narration: string;
  startMs: number;
  endMs: number;
  durationMs: number;
  speechDurationMs: number;
  startFrame: number;
  durationFrames: number;
  words: WordTiming[];
  resolvedSfx: ResolvedSfx[];
}

export interface TimingManifest {
  title: string;
  slug: string;
  fps: number;
  totalDurationMs: number;
  totalFrames: number;
  scenes: SceneTiming[];
}

export interface CaptionToken {
  text: string;
  startMs: number;
  endMs: number;
  timestampMs: number | null;
  confidence: number | null;
}

export function findWordFrame(
  scene: SceneTiming,
  query: string,
  fallbackFrame = 0
): number {
  const needle = query.toLowerCase().trim();
  const match = scene.words.find((w) =>
    w.text.toLowerCase().replace(/[^a-z0-9]/g, "").includes(needle.replace(/[^a-z0-9]/g, ""))
  );
  return match ? match.localStartFrame : fallbackFrame;
}
