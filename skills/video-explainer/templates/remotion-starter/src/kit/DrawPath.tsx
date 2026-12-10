import React, { useMemo } from "react";
import { Easing, interpolate, useCurrentFrame } from "remotion";
import { evolvePath, getLength, getPointAtLength } from "@remotion/paths";

export interface DrawPathProps {
  d: string;
  startFrame?: number;
  durationFrames?: number;
  stroke?: string;
  strokeWidth?: number;
  fill?: string;
  fillOpacity?: number;
  opacity?: number;
  showTip?: boolean;
  tipColor?: string;
  tipRadius?: number;
  dashedAfterDraw?: string;
  easing?: (t: number) => number;
}

export const DrawPath: React.FC<DrawPathProps> = ({
  d,
  startFrame = 0,
  durationFrames = 28,
  stroke = "#E2E8F0",
  strokeWidth = 3,
  fill = "none",
  fillOpacity = 0.2,
  opacity = 1,
  showTip = false,
  tipColor,
  tipRadius = 5,
  dashedAfterDraw,
  easing = Easing.bezier(0.22, 1, 0.36, 1),
}) => {
  const frame = useCurrentFrame();

  const totalLength = useMemo(() => {
    try {
      return getLength(d);
    } catch {
      return 0;
    }
  }, [d]);

  const progress = interpolate(
    frame,
    [startFrame, startFrame + Math.max(1, durationFrames)],
    [0, 1],
    {
      extrapolateLeft: "clamp",
      extrapolateRight: "clamp",
      easing,
    }
  );

  const evolved = useMemo(() => {
    if (totalLength <= 0) {
      return { strokeDasharray: "none", strokeDashoffset: 0 };
    }
    return evolvePath(progress, d);
  }, [progress, d, totalLength]);

  const tipPoint = useMemo(() => {
    if (!showTip || totalLength <= 0 || progress <= 0.01 || progress >= 0.985) {
      return null;
    }
    try {
      return getPointAtLength(d, progress * totalLength);
    } catch {
      return null;
    }
  }, [showTip, totalLength, progress, d]);

  const currentFillOpacity =
    fill === "none"
      ? 0
      : interpolate(progress, [0.7, 1], [0, fillOpacity], {
          extrapolateLeft: "clamp",
          extrapolateRight: "clamp",
        });

  if (progress <= 0) {
    return null;
  }

  const useFinalDash = Boolean(dashedAfterDraw && progress >= 0.995);

  return (
    <g opacity={opacity}>
      {fill !== "none" && currentFillOpacity > 0 && (
        <path d={d} fill={fill} fillOpacity={currentFillOpacity} stroke="none" />
      )}
      <path
        d={d}
        fill="none"
        stroke={stroke}
        strokeWidth={strokeWidth}
        strokeLinecap="round"
        strokeLinejoin="round"
        strokeDasharray={useFinalDash ? dashedAfterDraw : evolved.strokeDasharray}
        strokeDashoffset={useFinalDash ? 0 : evolved.strokeDashoffset}
      />
      {tipPoint && (
        <g>
          <circle
            cx={tipPoint.x}
            cy={tipPoint.y}
            r={tipRadius * 2.1}
            fill={tipColor ?? stroke}
            opacity={0.28}
          />
          <circle
            cx={tipPoint.x}
            cy={tipPoint.y}
            r={tipRadius}
            fill={tipColor ?? stroke}
          />
        </g>
      )}
    </g>
  );
};
