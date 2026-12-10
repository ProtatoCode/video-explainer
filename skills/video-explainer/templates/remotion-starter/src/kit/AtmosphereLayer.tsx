import React, { useMemo } from "react";
import { AbsoluteFill, useCurrentFrame, useVideoConfig } from "remotion";

export interface AtmosphereLayerProps {
  seed?: number;
  particleCount?: number;
  sparkleCount?: number;
  bokehCount?: number;
  driftSpeed?: number;
  inwardPull?: number; // 0 = gentle drift, >0 = particles accelerate inward toward center
  palette?: string[];
}

function hash(n: number, seed: number): number {
  const x = Math.sin(n * 127.1 + seed * 311.7) * 43758.5453123;
  return x - Math.floor(x);
}

export const AtmosphereLayer: React.FC<AtmosphereLayerProps> = ({
  seed = 7,
  particleCount = 34,
  sparkleCount = 12,
  bokehCount = 7,
  driftSpeed = 0.65,
  inwardPull = 0,
  palette = ["#00E5FF", "#FFD166", "#FF4D8D", "#C4B5FD", "#FFFFFF"],
}) => {
  const frame = useCurrentFrame();
  const { width, height } = useVideoConfig();

  const motes = useMemo(() => {
    return Array.from({ length: particleCount }).map((_, i) => ({
      bx: hash(i * 3 + 1, seed) * width,
      by: hash(i * 3 + 2, seed) * height,
      r: 1.5 + hash(i * 3 + 3, seed) * 2.8,
      vx: (hash(i * 5 + 1, seed) - 0.5) * 1.1,
      vy: (hash(i * 5 + 2, seed) - 0.5) * 0.8,
      phase: hash(i * 7 + 1, seed) * Math.PI * 2,
      color: palette[i % palette.length],
    }));
  }, [particleCount, seed, width, height, palette]);

  const sparkles = useMemo(() => {
    return Array.from({ length: sparkleCount }).map((_, i) => ({
      x: hash(i * 11 + 2, seed + 19) * width,
      y: hash(i * 11 + 5, seed + 19) * height,
      size: 8 + hash(i * 11 + 7, seed + 19) * 12,
      phase: hash(i * 13 + 3, seed + 19) * Math.PI * 2,
      color: i % 2 === 0 ? "#FFE066" : "#7DF9FF",
    }));
  }, [sparkleCount, seed, width, height]);

  const bokeh = useMemo(() => {
    return Array.from({ length: bokehCount }).map((_, i) => ({
      bx: hash(i * 17 + 4, seed + 43) * width,
      by: hash(i * 17 + 8, seed + 43) * height,
      r: 26 + hash(i * 17 + 9, seed + 43) * 54,
      phase: hash(i * 19 + 1, seed + 43) * Math.PI * 2,
      color: palette[(i + 1) % palette.length],
    }));
  }, [bokehCount, seed, width, height, palette]);

  const cx = width / 2;
  const cy = height / 2;

  return (
    <AbsoluteFill style={{ pointerEvents: "none" }}>
      <svg width={width} height={height} style={{ overflow: "hidden" }}>
        {/* Soft out-of-focus background bokeh orbs */}
        {bokeh.map((b, i) => {
          const x = (b.bx + Math.sin(frame * 0.015 * driftSpeed + b.phase) * 30 + width) % width;
          const y = (b.by + Math.cos(frame * 0.012 * driftSpeed + b.phase) * 24 + height) % height;
          return (
            <circle
              key={`bk-${i}`}
              cx={x}
              cy={y}
              r={b.r}
              fill={b.color}
              opacity={0.07 + 0.04 * Math.sin(frame * 0.04 + b.phase)}
            />
          );
        })}

        {/* Floating cosmic dust motes */}
        {motes.map((m, i) => {
          const rawX = (m.bx + m.vx * frame * driftSpeed + width) % width;
          const rawY = (m.by + m.vy * frame * driftSpeed + height) % height;
          const pullFactor = Math.min(0.95, inwardPull);
          const x = rawX + (cx - rawX) * pullFactor;
          const y = rawY + (cy - rawY) * pullFactor;
          const op = 0.25 + 0.55 * (0.5 + 0.5 * Math.sin(frame * 0.08 + m.phase));
          return <circle key={`mt-${i}`} cx={x} cy={y} r={m.r} fill={m.color} opacity={op} />;
        })}

        {/* Crisp 4-point Kurzgesagt diamond stars */}
        {sparkles.map((s, i) => {
          const tw = 0.55 + 0.45 * Math.sin(frame * 0.09 + s.phase);
          const sz = s.size * tw;
          const d = `M ${s.x} ${s.y - sz} Q ${s.x} ${s.y} ${s.x + sz} ${s.y} Q ${s.x} ${s.y} ${s.x} ${s.y + sz} Q ${s.x} ${s.y} ${s.x - sz} ${s.y} Q ${s.x} ${s.y} ${s.x} ${s.y - sz} Z`;
          return (
            <path
              key={`sp-${i}`}
              d={d}
              fill={s.color}
              opacity={0.35 + 0.55 * tw}
            />
          );
        })}
      </svg>
    </AbsoluteFill>
  );
};
