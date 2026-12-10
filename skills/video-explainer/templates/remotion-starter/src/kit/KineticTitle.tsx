import React from "react";
import { Easing, interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";
import type { VideoTheme } from "./themes";
import { RoughSketch } from "./RoughSketch";

export interface KineticTitleProps {
  title: string;
  eyebrow?: string;
  subtitle?: string;
  theme: VideoTheme;
  startFrame?: number;
  align?: "left" | "center";
  accentColor?: string;
  maxWidth?: number;
  underlineWidth?: number;
  showUnderline?: boolean;
}

export const KineticTitle: React.FC<KineticTitleProps> = ({
  title,
  eyebrow,
  subtitle,
  theme,
  startFrame = 0,
  align = "left",
  accentColor,
  maxWidth = 980,
  underlineWidth = 340,
  showUnderline = true,
}) => {
  const frame = useCurrentFrame();
  const { fps, width } = useVideoConfig();
  const isVertical = width < 1200;
  const col = accentColor ?? theme.accent;

  const localFrame = Math.max(0, frame - startFrame);

  const eyebrowOpacity = interpolate(localFrame, [0, 12], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  const titleSpring = spring({
    frame: localFrame,
    fps,
    config: { damping: 18, stiffness: 150, mass: 0.9 },
  });

  const titleY = interpolate(titleSpring, [0, 1], [48, 0]);
  const titleOpacity = interpolate(localFrame, [2, 16], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing: Easing.out(Easing.cubic),
  });

  const subOpacity = interpolate(localFrame, [14, 28], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const subY = interpolate(localFrame, [14, 28], [18, 0], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing: Easing.out(Easing.cubic),
  });

  const headlineFontSize = isVertical ? 58 : 72;
  const subtitleFontSize = isVertical ? 28 : 30;
  const textAlign = align;
  const justify = align === "center" ? "center" : "flex-start";

  return (
    <div
      style={{
        display: "flex",
        flexDirection: "column",
        alignItems: align === "center" ? "center" : "flex-start",
        textAlign,
        maxWidth,
        gap: 14,
      }}
    >
      {eyebrow && (
        <div
          style={{
            opacity: eyebrowOpacity,
            display: "inline-flex",
            alignItems: "center",
            justifyContent: justify,
            gap: 10,
            padding: "8px 16px",
            borderRadius: 999,
            backgroundColor: theme.surface,
            border: `1.5px solid ${theme.surfaceBorder}`,
            fontFamily: theme.fontMono,
            fontSize: isVertical ? 18 : 19,
            letterSpacing: "0.08em",
            textTransform: "uppercase",
            color: col,
            fontWeight: 700,
          }}
        >
          <span
            style={{
              width: 9,
              height: 9,
              borderRadius: "50%",
              backgroundColor: col,
            }}
          />
          {eyebrow}
        </div>
      )}

      <div style={{ overflow: "hidden", paddingBottom: 4 }}>
        <h1
          style={{
            margin: 0,
            fontFamily: theme.fontDisplay,
            fontSize: headlineFontSize,
            fontWeight: 800,
            lineHeight: 1.08,
            letterSpacing: "-0.025em",
            color: theme.text,
            opacity: titleOpacity,
            translate: `0px ${titleY}px`,
          }}
        >
          {title}
        </h1>
      </div>

      {showUnderline && (
        <svg
          width={underlineWidth}
          height={22}
          viewBox={`0 0 ${underlineWidth} 22`}
          style={{ overflow: "visible", marginTop: -8 }}
        >
          <RoughSketch
            shape="underline"
            x={4}
            y={10}
            width={underlineWidth - 8}
            stroke={theme.accentWarm}
            strokeWidth={4}
            seed={91}
            startFrame={startFrame + 10}
            durationFrames={22}
          />
        </svg>
      )}

      {subtitle && (
        <p
          style={{
            margin: 0,
            fontFamily: theme.fontBody,
            fontSize: subtitleFontSize,
            lineHeight: 1.4,
            color: theme.textMuted,
            opacity: subOpacity,
            translate: `0px ${subY}px`,
            maxWidth: maxWidth * 0.92,
          }}
        >
          {subtitle}
        </p>
      )}
    </div>
  );
};
