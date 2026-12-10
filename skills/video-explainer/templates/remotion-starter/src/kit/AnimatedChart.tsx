import React from "react";
import { Easing, interpolate, useCurrentFrame } from "remotion";
import type { VideoTheme } from "./themes";

export interface ChartBarItem {
  label: string;
  value: number; // 0..100 normalized or arbitrary positive
  displayValue?: string;
  color?: string;
  highlight?: boolean;
}

export interface AnimatedChartProps {
  title?: string;
  items: ChartBarItem[];
  maxValue?: number;
  theme: VideoTheme;
  startFrame?: number;
  staggerFrames?: number;
  barDurationFrames?: number;
  width?: number;
}

export const AnimatedChart: React.FC<AnimatedChartProps> = ({
  title,
  items,
  maxValue,
  theme,
  startFrame = 0,
  staggerFrames = 6,
  barDurationFrames = 24,
  width = 620,
}) => {
  const frame = useCurrentFrame();
  const max = maxValue ?? Math.max(1, ...items.map((i) => Math.abs(i.value)));

  const cardOpacity = interpolate(frame, [startFrame, startFrame + 10], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  return (
    <div
      style={{
        width,
        padding: "24px 28px",
        borderRadius: 20,
        backgroundColor: theme.surface,
        border: `1.5px solid ${theme.surfaceBorder}`,
        opacity: cardOpacity,
        display: "flex",
        flexDirection: "column",
        gap: 16,
      }}
    >
      {title && (
        <div
          style={{
            fontFamily: theme.fontDisplay,
            fontSize: 22,
            fontWeight: 700,
            color: theme.text,
            letterSpacing: "-0.01em",
          }}
        >
          {title}
        </div>
      )}

      <div style={{ display: "flex", flexDirection: "column", gap: 13 }}>
        {items.map((item, idx) => {
          const itemStart = startFrame + idx * staggerFrames;
          const progress = interpolate(
            frame,
            [itemStart, itemStart + barDurationFrames],
            [0, 1],
            {
              extrapolateLeft: "clamp",
              extrapolateRight: "clamp",
              easing: Easing.out(Easing.cubic),
            }
          );

          const pct = Math.max(0, Math.min(100, (item.value / max) * 100));
          const barColor =
            item.color ?? (item.highlight ? theme.accentWarm : theme.accent);

          return (
            <div key={item.label} style={{ display: "flex", flexDirection: "column", gap: 6 }}>
              <div
                style={{
                  display: "flex",
                  justifyContent: "space-between",
                  alignItems: "baseline",
                  fontFamily: theme.fontBody,
                  fontSize: 18,
                  fontWeight: item.highlight ? 700 : 500,
                  color: item.highlight ? barColor : theme.text,
                }}
              >
                <span>{item.label}</span>
                <span
                  style={{
                    fontFamily: theme.fontMono,
                    fontSize: 17,
                    color: item.highlight ? barColor : theme.textMuted,
                    opacity: progress,
                  }}
                >
                  {item.displayValue ?? `${Math.round(item.value * progress)}`}
                </span>
              </div>

              <div
                style={{
                  width: "100%",
                  height: 14,
                  borderRadius: 999,
                  backgroundColor: theme.isDark
                    ? "rgba(255, 255, 255, 0.08)"
                    : "rgba(15, 23, 42, 0.08)",
                  overflow: "hidden",
                }}
              >
                <div
                  style={{
                    width: `${pct * progress}%`,
                    height: "100%",
                    borderRadius: 999,
                    backgroundColor: barColor,
                  }}
                />
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
};
