import React from "react";
import { AbsoluteFill, Sequence, staticFile } from "remotion";
import { Audio } from "@remotion/media";
import type { Caption } from "@remotion/captions";
import {
  getTheme,
  KineticTitle,
  SceneFrame,
  WordCaptions,
} from "./kit";
import type { ThemeName, TimingManifest } from "./types";
import manifestJson from "./data/timing_manifest.json";
import captionsJson from "./data/captions.json";

const manifest = manifestJson as TimingManifest;
const captions = captionsJson as Caption[];

export interface VideoProps {
  themeName?: ThemeName;
  includeAudio?: boolean;
}

export const ExplainerVideo: React.FC<VideoProps> = ({
  themeName = "midnight-slate",
  includeAudio = false,
}) => {
  const theme = getTheme(themeName);

  return (
    <AbsoluteFill style={{ backgroundColor: theme.bg }}>
      {includeAudio && <Audio src={staticFile("master_audio.mp3")} />}

      {manifest.scenes.map((scene, idx) => (
        <Sequence
          key={scene.id}
          from={scene.startFrame}
          durationInFrames={scene.durationFrames}
        >
          <SceneFrame
            chapter={scene.chapter}
            sceneIndex={idx}
            totalScenes={manifest.scenes.length}
            durationFrames={scene.durationFrames}
            theme={theme}
          >
            <KineticTitle
              eyebrow={scene.chapter}
              title={manifest.title}
              subtitle={scene.narration}
              theme={theme}
            />
          </SceneFrame>
        </Sequence>
      ))}

      <WordCaptions captions={captions} theme={theme} />
    </AbsoluteFill>
  );
};
