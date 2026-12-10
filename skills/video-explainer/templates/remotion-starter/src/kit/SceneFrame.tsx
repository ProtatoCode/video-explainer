import React from "react";
import { AbsoluteFill, interpolate, useCurrentFrame, useVideoConfig } from "remotion";
import type { VideoTheme } from "./themes";

export interface SceneFrameProps {
  chapter: string;
  sceneIndex: number;
  totalScenes: number;
  durationFrames: number;
  theme: VideoTheme;
  fadeFrames?: number;
  children: React.ReactNode;
}

export const SceneFrame: React.FC<SceneFrameProps> = ({
  chapter,
  sceneIndex,
  totalScenes,
  durationFrames,
  theme,
  fadeFrames = 8,
  children,
}) => {
  const frame = useCurrentFrame();
  const { width, height } = useVideoConfig();
  const isVertical = width < 1200;

  const fadeIn =
    sceneIndex === 0
      ? interpolate(frame, [0, fadeFrames], [0, 1], {
          extrapolateLeft: "clamp",
          extrapolateRight: "clamp",
        })
      : interpolate(frame, [0, fadeFrames], [0.15, 1], {
          extrapolateLeft: "clamp",
          extrapolateRight: "clamp",
        });

  const fadeOut =
    sceneIndex === totalScenes - 1
      ? interpolate(frame, [Math.max(1, durationFrames - 12), durationFrames], [1, 0], {
          extrapolateLeft: "clamp",
          extrapolateRight: "clamp",
        })
      : interpolate(frame, [Math.max(1, durationFrames - fadeFrames), durationFrames], [1, 0.15], {
          extrapolateLeft: "clamp",
          extrapolateRight: "clamp",
        });

  const contentOpacity = Math.min(fadeIn, fadeOut);
  const topPad = isVertical ? 150 : 94;
  const bottomPad = isVertical ? 320 : 170;
  const sidePad = isVertical ? 64 : 88;

  return (
    <AbsoluteFill
      style={{
        backgroundColor: theme.bg,
        color: theme.text,
        overflow: "hidden",
      }}
    >
      {/* Subtle architectural grid backdrop */}
      <svg
        width={width}
        height={height}
        style={{ position: "absolute", inset: 0, pointerEvents: "none" }}
      >
        <defs>
          <pattern
            id={`grid-${sceneIndex}`}
            width="64"
            height="64"
            patternUnits="userSpaceOnUse"
          >
            <path
              d="M 64 0 L 0 0 0 64"
              fill="none"
              stroke={theme.grid}
              strokeWidth="1"
            />
          </pattern>
        </defs>
        <rect width="100%" height="100%" fill={`url(#grid-${sceneIndex})`} />
      </svg>

      {/* Top Editorial Header & Chapter Strip */}
      <div
        style={{
          position: "absolute",
          top: isVertical ? 54 : 30,
          left: sidePad,
          right: sidePad,
          display: "flex",
          justifyContent: "space-between",
          alignItems: "center",
          zIndex: 20,
        }}
      >
        <div
          style={{
            display: "inline-flex",
            alignItems: "center",
            gap: 10,
            padding: "6px 14px",
            borderRadius: 999,
            backgroundColor: theme.surface,
            border: `1px solid ${theme.surfaceBorder}`,
            fontFamily: theme.fontMono,
            fontSize: isVertical ? 18 : 16,
            color: theme.textMuted,
            letterSpacing: "0.05em",
            textTransform: "uppercase",
          }}
        >
          <span style={{ color: theme.accent, fontWeight: 700 }}>
            0{sceneIndex + 1} / 0{totalScenes}
          </span>
          <span>•</span>
          <span>{chapter}</span>
        </div>

        {/* Segmented chapter progress pills */}
        <div style={{ display: "flex", gap: 6, alignItems: "center" }}>
          {Array.from({ length: totalScenes }).map((_, i) => {
            const active = i === sceneIndex;
            const past = i < sceneIndex;
            return (
              <div
                key={i}
                style={{
                  width: active ? 32 : 12,
                  height: 6,
                  borderRadius: 999,
                  backgroundColor: active
                    ? theme.accent
                    : past
                    ? `${theme.accent}66`
                    : theme.surfaceBorder,
                }}
              />
            );
          })}
        </div>
      </div>

      {/* Strict Safe-Zone Stage (keeps graphics clear of top header & bottom captions) */}
      <div
        style={{
          position: "absolute",
          top: topPad,
          left: sidePad,
          right: sidePad,
          bottom: bottomPad,
          opacity: contentOpacity,
          display: "flex",
          flexDirection: "column",
          justifyContent: "center",
        }}
      >
        {children}
      </div>
    </AbsoluteFill>
  );
};
