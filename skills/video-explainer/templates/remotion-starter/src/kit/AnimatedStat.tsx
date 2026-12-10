import React from "react";
import { Easing, interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";
import type { VideoTheme } from "./themes";

export interface AnimatedStatProps {
  value: number;
  suffix?: string;
  prefix?: string;
  decimals?: number;
  label: string;
  sublabel?: string;
  theme: VideoTheme;
  startFrame?: number;
  durationFrames?: number;
  accentColor?: string;
  width?: number | string;
}

export const AnimatedStat: React.FC<AnimatedStatProps> = ({
  value,
  suffix = "",
  prefix = "",
  decimals = 0,
  label,
  sublabel,
  theme,
  startFrame = 0,
  durationFrames = 36,
  accentColor,
  width = "auto",
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const localFrame = Math.max(0, frame - startFrame);
  const col = accentColor ?? theme.accent;

  const enter = spring({
    frame: localFrame,
    fps,
    config: { damping: 16, stiffness: 140, mass: 0.85 },
  });

  const countProgress = interpolate(localFrame, [0, Math.max(1, durationFrames)], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing: Easing.out(Easing.cubic),
  });

  const currentVal = (value * countProgress).toFixed(decimals);
  const scale = interpolate(enter, [0, 1], [0.88, 1]);
  const opacity = interpolate(localFrame, [0, 10], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  return (
    <div
      style={{
        width,
        padding: "24px 30px",
        borderRadius: 20,
        backgroundColor: theme.surface,
        border: `1.5px solid ${theme.surfaceBorder}`,
        boxShadow: theme.isDark
          ? "0 18px 42px rgba(0, 0, 0, 0.4)"
          : "0 14px 32px rgba(15, 23, 42, 0.08)",
        opacity,
        scale: String(scale),
        display: "flex",
        flexDirection: "column",
        gap: 6,
      }}
    >
      <div
        style={{
          fontFamily: theme.fontMono,
          fontSize: 58,
          fontWeight: 800,
          lineHeight: 1.05,
          color: col,
          fontVariantNumeric: "tabular-nums",
        }}
      >
        {prefix}
        {currentVal}
        {suffix}
      </div>
      <div
        style={{
          fontFamily: theme.fontDisplay,
          fontSize: 24,
          fontWeight: 700,
          color: theme.text,
          lineHeight: 1.25,
        }}
      >
        {label}
      </div>
      {sublabel && (
        <div
          style={{
            fontFamily: theme.fontBody,
            fontSize: 18,
            color: theme.textMuted,
            lineHeight: 1.3,
          }}
        >
          {sublabel}
        </div>
      )}
    </div>
  );
};
