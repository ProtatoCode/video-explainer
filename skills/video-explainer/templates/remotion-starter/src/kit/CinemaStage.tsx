import React from "react";
import {
  AbsoluteFill,
  Easing,
  Img,
  interpolate,
  staticFile,
  useCurrentFrame,
} from "remotion";
import type { VideoTheme } from "./themes";

export interface CinemaStageProps {
  sceneIndex: number;
  totalScenes: number;
  durationFrames: number;
  theme: VideoTheme;
  backdropSrc?: string;
  backdropOpacity?: number;
  zoomFrom?: number;
  zoomTo?: number;
  panX?: [number, number];
  panY?: [number, number];
  shakeAtFrame?: number;
  shakeDuration?: number;
  shakeIntensity?: number;
  flashAtFrame?: number;
  flashDuration?: number;
  flashColor?: string;
  children: React.ReactNode;
}

export const CinemaStage: React.FC<CinemaStageProps> = ({
  sceneIndex,
  totalScenes,
  durationFrames,
  theme,
  backdropSrc,
  backdropOpacity = 0.92,
  zoomFrom = 1.0,
  zoomTo = 1.06,
  panX = [0, 0],
  panY = [0, 0],
  shakeAtFrame,
  shakeDuration = 22,
  shakeIntensity = 18,
  flashAtFrame,
  flashDuration = 18,
  flashColor = "#FFFBEB",
  children,
}) => {
  const frame = useCurrentFrame();

  const progress = interpolate(frame, [0, Math.max(1, durationFrames)], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing: Easing.inOut(Easing.sin),
  });

  const camScale = interpolate(progress, [0, 1], [zoomFrom, zoomTo]);
  const camX = interpolate(progress, [0, 1], panX);
  const camY = interpolate(progress, [0, 1], panY);

  // Deterministic camera impact shake
  let shakeX = 0;
  let shakeY = 0;
  if (
    shakeAtFrame !== undefined &&
    frame >= shakeAtFrame &&
    frame <= shakeAtFrame + shakeDuration
  ) {
    const dt = frame - shakeAtFrame;
    const decay = Math.exp(-dt / Math.max(4, shakeDuration * 0.32));
    shakeX = Math.sin(dt * 2.7) * shakeIntensity * decay;
    shakeY = Math.cos(dt * 3.3) * shakeIntensity * 0.75 * decay;
  }

  // Smooth cross-dissolve edges without shortening scene duration
  const fadeIn =
    sceneIndex === 0
      ? interpolate(frame, [0, 10], [0, 1], {
          extrapolateLeft: "clamp",
          extrapolateRight: "clamp",
        })
      : interpolate(frame, [0, 9], [0.25, 1], {
          extrapolateLeft: "clamp",
          extrapolateRight: "clamp",
        });

  const fadeOut =
    sceneIndex === totalScenes - 1
      ? interpolate(frame, [Math.max(1, durationFrames - 14), durationFrames], [1, 0], {
          extrapolateLeft: "clamp",
          extrapolateRight: "clamp",
        })
      : interpolate(frame, [Math.max(1, durationFrames - 9), durationFrames], [1, 0.25], {
          extrapolateLeft: "clamp",
          extrapolateRight: "clamp",
        });

  const stageOpacity = Math.min(fadeIn, fadeOut);

  let flashOpacity = 0;
  if (
    flashAtFrame !== undefined &&
    frame >= flashAtFrame &&
    frame <= flashAtFrame + flashDuration
  ) {
    flashOpacity = interpolate(
      frame,
      [flashAtFrame, flashAtFrame + 3, flashAtFrame + flashDuration],
      [0, 0.92, 0],
      { extrapolateLeft: "clamp", extrapolateRight: "clamp" }
    );
  }

  return (
    <AbsoluteFill style={{ backgroundColor: theme.bg, overflow: "hidden" }}>
      <AbsoluteFill
        style={{
          opacity: stageOpacity,
          transform: `translate(${(camX + shakeX).toFixed(2)}px, ${(camY + shakeY).toFixed(2)}px) scale(${camScale.toFixed(4)})`,
          transformOrigin: "center center",
        }}
      >
        {backdropSrc && (
          <Img
            src={staticFile(backdropSrc)}
            style={{
              position: "absolute",
              inset: 0,
              width: "100%",
              height: "100%",
              objectFit: "cover",
              opacity: backdropOpacity,
            }}
          />
        )}

        {/* Subtle cinematic bottom-edge gradient so frameless subtitles always pop */}
        <div
          style={{
            position: "absolute",
            left: 0,
            right: 0,
            bottom: 0,
            height: "24%",
            background:
              "linear-gradient(to top, rgba(6, 4, 20, 0.72) 0%, rgba(6, 4, 20, 0.25) 55%, rgba(6, 4, 20, 0) 100%)",
            pointerEvents: "none",
          }}
        />

        {/* Full-bleed edge-to-edge stage */}
        <AbsoluteFill>{children}</AbsoluteFill>
      </AbsoluteFill>

      {flashOpacity > 0 && (
        <AbsoluteFill
          style={{
            backgroundColor: flashColor,
            opacity: flashOpacity,
            pointerEvents: "none",
          }}
        />
      )}
    </AbsoluteFill>
  );
};
