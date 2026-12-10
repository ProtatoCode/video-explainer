import React, { useMemo } from "react";
import rough from "roughjs";
import { DrawPath } from "./DrawPath";

export type RoughShapeType =
  | "rect"
  | "circle"
  | "ellipse"
  | "line"
  | "underline"
  | "arrow"
  | "bracket";

export interface RoughSketchProps {
  shape: RoughShapeType;
  x?: number;
  y?: number;
  width?: number;
  height?: number;
  x2?: number;
  y2?: number;
  diameter?: number;
  stroke?: string;
  strokeWidth?: number;
  fill?: string;
  fillStyle?: "hachure" | "solid" | "zigzag" | "cross-hatch" | "dots";
  roughness?: number;
  bowing?: number;
  seed?: number;
  startFrame?: number;
  durationFrames?: number;
  showTip?: boolean;
  tipColor?: string;
}

export const RoughSketch: React.FC<RoughSketchProps> = ({
  shape,
  x = 0,
  y = 0,
  width = 200,
  height = 100,
  x2 = 200,
  y2 = 0,
  diameter = 140,
  stroke = "#F59E0B",
  strokeWidth = 3,
  fill,
  fillStyle = "hachure",
  roughness = 1.4,
  bowing = 1.2,
  seed = 1337,
  startFrame = 0,
  durationFrames = 26,
  showTip = false,
  tipColor,
}) => {
  const pathInfos = useMemo(() => {
    const gen = rough.generator();
    const opts = {
      seed,
      roughness,
      bowing,
      stroke,
      strokeWidth,
      fill,
      fillStyle,
      fillWeight: Math.max(1, strokeWidth * 0.55),
      hachureGap: 8,
    };

    const drawables = [];
    if (shape === "rect") {
      drawables.push(gen.rectangle(x, y, width, height, opts));
    } else if (shape === "circle") {
      drawables.push(gen.circle(x, y, diameter, opts));
    } else if (shape === "ellipse") {
      drawables.push(gen.ellipse(x, y, width, height, opts));
    } else if (shape === "line") {
      drawables.push(gen.line(x, y, x2, y2, opts));
    } else if (shape === "underline") {
      drawables.push(gen.line(x, y, x + width, y - 2, opts));
      drawables.push(
        gen.line(x + width * 0.06, y + 6, x + width * 0.92, y + 4, {
          ...opts,
          seed: seed + 17,
          strokeWidth: Math.max(1.5, strokeWidth * 0.75),
        })
      );
    } else if (shape === "arrow") {
      drawables.push(gen.line(x, y, x2, y2, opts));
      const angle = Math.atan2(y2 - y, x2 - x);
      const headLen = Math.min(24, Math.max(12, Math.hypot(x2 - x, y2 - y) * 0.18));
      const a1x = x2 - headLen * Math.cos(angle - Math.PI / 6);
      const a1y = y2 - headLen * Math.sin(angle - Math.PI / 6);
      const a2x = x2 - headLen * Math.cos(angle + Math.PI / 6);
      const a2y = y2 - headLen * Math.sin(angle + Math.PI / 6);
      drawables.push(gen.line(x2, y2, a1x, a1y, { ...opts, seed: seed + 3 }));
      drawables.push(gen.line(x2, y2, a2x, a2y, { ...opts, seed: seed + 7 }));
    } else if (shape === "bracket") {
      const cap = Math.min(18, width * 0.2);
      const pts: [number, number][] = [
        [x + cap, y],
        [x, y],
        [x, y + height],
        [x + cap, y + height],
      ];
      drawables.push(gen.linearPath(pts, opts));
    }

    const out: Array<{ d: string; isFill: boolean; strokeCol: string; width: number }> = [];
    for (const dObj of drawables) {
      for (const pInfo of gen.toPaths(dObj)) {
        out.push({
          d: pInfo.d,
          isFill: pInfo.fill !== "none" && Boolean(pInfo.fill),
          strokeCol: pInfo.stroke === "none" ? stroke : pInfo.stroke,
          width: pInfo.strokeWidth || strokeWidth,
        });
      }
    }
    return out;
  }, [
    shape,
    x,
    y,
    width,
    height,
    x2,
    y2,
    diameter,
    stroke,
    strokeWidth,
    fill,
    fillStyle,
    roughness,
    bowing,
    seed,
  ]);

  const count = Math.max(1, pathInfos.length);
  const perStroke = Math.max(8, Math.round((durationFrames * 0.75) / count));
  const stagger = count > 1 ? Math.max(2, Math.floor((durationFrames - perStroke) / (count - 1))) : 0;

  return (
    <g>
      {pathInfos.map((info, idx) => (
        <DrawPath
          key={idx}
          d={info.d}
          startFrame={startFrame + idx * stagger}
          durationFrames={perStroke}
          stroke={info.strokeCol}
          strokeWidth={info.width}
          showTip={showTip && idx === 0}
          tipColor={tipColor ?? stroke}
        />
      ))}
    </g>
  );
};
