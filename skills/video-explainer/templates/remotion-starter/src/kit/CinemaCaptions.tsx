import React, { useMemo } from "react";
import { useCurrentFrame, useVideoConfig } from "remotion";
import { createTikTokStyleCaptions, type Caption } from "@remotion/captions";
import type { VideoTheme } from "./themes";

export interface CinemaCaptionsProps {
  captions: Caption[];
  theme: VideoTheme;
  combineTokensWithinMilliseconds?: number;
}

export const CinemaCaptions: React.FC<CinemaCaptionsProps> = ({
  captions,
  theme,
  combineTokensWithinMilliseconds = 1350,
}) => {
  const frame = useCurrentFrame();
  const { fps, width } = useVideoConfig();
  const currentMs = (frame / fps) * 1000;
  const isVertical = width < 1200;

  const { pages } = useMemo(() => {
    return createTikTokStyleCaptions({
      captions,
      combineTokensWithinMilliseconds,
      breakOnSilenceAfterMilliseconds: 500,
    });
  }, [captions, combineTokensWithinMilliseconds]);

  const activePage = useMemo(() => {
    for (let i = 0; i < pages.length; i++) {
      const page = pages[i];
      const nextStart = i + 1 < pages.length ? pages[i + 1].startMs : Infinity;
      const pageEnd = Math.min(nextStart - 10, page.startMs + page.durationMs + 180);
      if (currentMs >= page.startMs && currentMs <= pageEnd) {
        return page;
      }
    }
    return null;
  }, [pages, currentMs]);

  if (!activePage) {
    return null;
  }

  return (
    <div
      style={{
        position: "absolute",
        left: 0,
        right: 0,
        bottom: isVertical ? 148 : 48,
        display: "flex",
        justifyContent: "center",
        pointerEvents: "none",
        zIndex: 60,
        padding: isVertical ? "0 56px" : "0 180px",
      }}
    >
      <div
        style={{
          maxWidth: isVertical ? 940 : 1280,
          textAlign: "center",
          lineHeight: 1.25,
          whiteSpace: "pre-wrap",
          textShadow:
            "0 4px 16px rgba(0, 0, 0, 0.96), 0 1px 4px rgba(0, 0, 0, 1), 0 0 28px rgba(0, 0, 0, 0.75)",
        }}
      >
        {activePage.tokens.map((token, idx) => {
          const isActive = currentMs >= token.fromMs && currentMs <= token.toMs;
          const isSpoken = currentMs > token.toMs;
          return (
            <span
              key={`${idx}-${token.fromMs}`}
              style={{
                fontFamily: theme.fontDisplay,
                fontSize: isVertical ? 44 : 42,
                fontWeight: isActive ? 800 : 700,
                letterSpacing: "-0.015em",
                color: isActive
                  ? theme.captionHighlight
                  : isSpoken
                  ? "#FFFFFF"
                  : "rgba(255, 255, 255, 0.78)",
                whiteSpace: "pre-wrap",
              }}
            >
              {token.text}
            </span>
          );
        })}
      </div>
    </div>
  );
};
