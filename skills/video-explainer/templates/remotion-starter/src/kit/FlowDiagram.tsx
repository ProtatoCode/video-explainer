import React from "react";
import { interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";
import type { VideoTheme } from "./themes";
import { DrawPath } from "./DrawPath";

export interface FlowStep {
  title: string;
  subtitle?: string;
  badge?: string;
  accentColor?: string;
  activeAtFrame?: number;
}

export interface FlowDiagramProps {
  steps: FlowStep[];
  theme: VideoTheme;
  startFrame?: number;
  stepStaggerFrames?: number;
  direction?: "horizontal" | "vertical";
  width?: number;
}

export const FlowDiagram: React.FC<FlowDiagramProps> = ({
  steps,
  theme,
  startFrame = 0,
  stepStaggerFrames = 18,
  direction = "horizontal",
  width = 1480,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  const isHorizontal = direction === "horizontal";

  return (
    <div
      style={{
        width,
        display: "flex",
        flexDirection: isHorizontal ? "row" : "column",
        alignItems: "center",
        justifyContent: "center",
        gap: isHorizontal ? 12 : 14,
      }}
    >
      {steps.map((step, idx) => {
        const sFrame = startFrame + idx * stepStaggerFrames;
        const local = Math.max(0, frame - sFrame);
        const pop = spring({
          frame: local,
          fps,
          config: { damping: 16, stiffness: 150, mass: 0.85 },
        });
        const opacity = interpolate(local, [0, 10], [0, 1], {
          extrapolateLeft: "clamp",
          extrapolateRight: "clamp",
        });
        const scale = interpolate(pop, [0, 1], [0.88, 1]);
        const col = step.accentColor ?? theme.accent;
        const isHighlighted =
          step.activeAtFrame !== undefined ? frame >= step.activeAtFrame : frame >= sFrame;

        return (
          <React.Fragment key={step.title}>
            <div
              style={{
                flex: isHorizontal ? 1 : undefined,
                width: isHorizontal ? undefined : "100%",
                padding: isHorizontal ? "26px 26px" : "20px 26px",
                borderRadius: 20,
                backgroundColor: theme.surface,
                border: `2px solid ${isHighlighted ? col : theme.surfaceBorder}`,
                boxShadow: isHighlighted
                  ? `0 12px 32px ${col}26`
                  : "none",
                opacity,
                scale: String(scale),
                display: "flex",
                flexDirection: "column",
                gap: 10,
              }}
            >
              <div
                style={{
                  display: "inline-flex",
                  alignSelf: "flex-start",
                  padding: "5px 12px",
                  borderRadius: 999,
                  backgroundColor: `${col}22`,
                  color: col,
                  fontFamily: theme.fontMono,
                  fontSize: 15,
                  fontWeight: 700,
                  letterSpacing: "0.06em",
                  textTransform: "uppercase",
                }}
              >
                {step.badge ?? `Step ${idx + 1}`}
              </div>
              <div
                style={{
                  fontFamily: theme.fontDisplay,
                  fontSize: 28,
                  fontWeight: 800,
                  color: theme.text,
                  lineHeight: 1.15,
                }}
              >
                {step.title}
              </div>
              {step.subtitle && (
                <div
                  style={{
                    fontFamily: theme.fontBody,
                    fontSize: 20,
                    color: theme.textMuted,
                    lineHeight: 1.35,
                  }}
                >
                  {step.subtitle}
                </div>
              )}
            </div>

            {idx < steps.length - 1 && (
              <svg
                width={isHorizontal ? 58 : 40}
                height={isHorizontal ? 32 : 44}
                viewBox={isHorizontal ? "0 0 58 32" : "0 0 40 44"}
                style={{ flexShrink: 0, overflow: "visible" }}
              >
                {isHorizontal ? (
                  <DrawPath
                    d="M 4 16 L 48 16 M 38 7 L 50 16 L 38 25"
                    startFrame={sFrame + 8}
                    durationFrames={14}
                    stroke={col}
                    strokeWidth={3.5}
                    showTip
                  />
                ) : (
                  <DrawPath
                    d="M 20 2 L 20 38 M 11 28 L 20 40 L 29 28"
                    startFrame={sFrame + 8}
                    durationFrames={14}
                    stroke={col}
                    strokeWidth={3.5}
                    showTip
                  />
                )}
              </svg>
            )}
          </React.Fragment>
        );
      })}
    </div>
  );
};
