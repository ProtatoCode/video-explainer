import React from "react";
import { interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";
import type { VideoTheme } from "./themes";

export interface WowCalloutProps {
  text: string;
  subtext?: string;
  theme: VideoTheme;
  startFrame: number;
  endFrame?: number;
  x?: number | string;
  y?: number | string;
  color?: string;
  fontSize?: number;
  align?: "left" | "center" | "right";
}

export const WowCallout: React.FC<WowCalloutProps> = ({
  text,
  subtext,
  theme,
  startFrame,
  endFrame,
  x = "50%",
  y = "16%",
  color,
  fontSize = 68,
  align = "center",
}) => {
  const frame = useCurrentFrame();
  const { fps, width } = useVideoConfig();
  const isVertical = width < 1200;

  if (frame < startFrame || (endFrame !== undefined && frame > endFrame)) {
    return null;
  }

  const local = frame - startFrame;
  const pop = spring({
    frame: local,
    fps,
    config: { damping: 14, stiffness: 180, mass: 0.8 },
  });

  const fadeOut =
    endFrame !== undefined
      ? interpolate(frame, [endFrame - 12, endFrame], [1, 0], {
          extrapolateLeft: "clamp",
          extrapolateRight: "clamp",
        })
      : 1;

  const col = color ?? theme.accentWarm;
  const scaledSize = isVertical ? Math.round(fontSize * 0.82) : fontSize;
  const tx = align === "center" ? "-50%" : align === "right" ? "-100%" : "0%";

  return (
    <div
      style={{
        position: "absolute",
        left: x,
        top: y,
        transform: `translate(${tx}, -50%) scale(${interpolate(pop, [0, 1], [0.76, 1]).toFixed(3)})`,
        opacity: Math.min(interpolate(local, [0, 8], [0, 1], { extrapolateRight: "clamp" }), fadeOut),
        textAlign: align,
        pointerEvents: "none",
        zIndex: 40,
        padding: "14px 44px",
        background: "radial-gradient(ellipse at center, rgba(6,3,22,0.58) 0%, rgba(6,3,22,0) 72%)",
      }}
    >
      <div
        style={{
          fontFamily: theme.fontDisplay,
          fontSize: scaledSize,
          fontWeight: 800,
          letterSpacing: "-0.025em",
          lineHeight: 1.05,
          color: col,
          WebkitTextStroke: "1.5px rgba(8,4,24,0.72)",
          paintOrder: "stroke fill",
          textShadow: `0 4px 10px rgba(4,2,14,0.95), 0 8px 28px rgba(4,2,14,0.92), 0 0 32px ${col}44`,
          whiteSpace: "nowrap",
        }}
      >
        {text}
      </div>
      {subtext && (
        <div
          style={{
            marginTop: 6,
            fontFamily: theme.fontBody,
            fontSize: isVertical ? 26 : 26,
            fontWeight: 600,
            color: "#FFFFFF",
            textShadow: "0 2px 8px rgba(4,2,14,0.98), 0 4px 16px rgba(4,2,14,0.95)",
          }}
        >
          {subtext}
        </div>
      )}
    </div>
  );
};
