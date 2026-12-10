import React, { useMemo } from "react";
import { useCurrentFrame, useVideoConfig } from "remotion";
import { createTikTokStyleCaptions, type Caption } from "@remotion/captions";
import type { VideoTheme } from "./themes";

export interface WordCaptionsProps {
  captions: Caption[];
  theme: VideoTheme;
  combineTokensWithinMilliseconds?: number;
}

export const WordCaptions: React.FC<WordCaptionsProps> = ({
  captions,
  theme,
  combineTokensWithinMilliseconds = 1750,
}) => {
  const frame = useCurrentFrame();
  const { fps, width } = useVideoConfig();
  const currentMs = (frame / fps) * 1000;
  const isVertical = width < 1200;

  const { pages } = useMemo(() => {
    return createTikTokStyleCaptions({
      captions,
      combineTokensWithinMilliseconds,
      breakOnSilenceAfterMilliseconds: 650,
    });
  }, [captions, combineTokensWithinMilliseconds]);

  const activePage = useMemo(() => {
    for (let i = 0; i < pages.length; i++) {
      const page = pages[i];
      const nextStart = i + 1 < pages.length ? pages[i + 1].startMs : Infinity;
      const pageEnd = Math.min(nextStart - 10, page.startMs + page.durationMs + 220);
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
        bottom: isVertical ? 140 : 42,
        display: "flex",
        justifyContent: "center",
        pointerEvents: "none",
        zIndex: 50,
        padding: isVertical ? "0 48px" : "0 140px",
      }}
    >
      <div
        style={{
          maxWidth: isVertical ? 960 : 1320,
          padding: isVertical ? "14px 26px" : "12px 28px",
          borderRadius: 18,
          backgroundColor: theme.captionBg,
          border: `1px solid ${theme.surfaceBorder}`,
          boxShadow: "0 10px 30px rgba(0, 0, 0, 0.35)",
          textAlign: "center",
          lineHeight: 1.32,
          whiteSpace: "pre-wrap",
        }}
      >
        {activePage.tokens.map((token, idx) => {
          const isActive = currentMs >= token.fromMs && currentMs <= token.toMs;
          const isSpoken = currentMs > token.toMs;
          return (
            <span
              key={`${idx}-${token.fromMs}`}
              style={{
                fontFamily: theme.fontBody,
                fontSize: isVertical ? 36 : 34,
                fontWeight: isActive ? 800 : 600,
                color: isActive
                  ? theme.captionHighlight
                  : isSpoken
                  ? theme.captionText
                  : "rgba(226, 232, 240, 0.74)",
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
