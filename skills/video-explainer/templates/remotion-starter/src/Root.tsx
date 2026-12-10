import React from "react";
import { Composition } from "remotion";
import { ensureFontsLoaded } from "./kit";
import { ExplainerVideo, type VideoProps } from "./Video";
import manifestJson from "./data/timing_manifest.json";
import type { TimingManifest } from "./types";

ensureFontsLoaded();

const manifest = manifestJson as TimingManifest;

export const RemotionRoot: React.FC = () => {
  const defaultProps: VideoProps = {
    themeName: "kurzgesagt-cosmos",
    includeAudio: false,
  };

  return (
    <>
      <Composition
        id="Explainer16x9"
        component={ExplainerVideo as React.ComponentType<Record<string, unknown>>}
        durationInFrames={manifest.totalFrames}
        fps={manifest.fps}
        width={1920}
        height={1080}
        defaultProps={defaultProps as unknown as Record<string, unknown>}
      />
      <Composition
        id="Explainer9x16"
        component={ExplainerVideo as React.ComponentType<Record<string, unknown>>}
        durationInFrames={manifest.totalFrames}
        fps={manifest.fps}
        width={1080}
        height={1920}
        defaultProps={defaultProps as unknown as Record<string, unknown>}
      />
    </>
  );
};
