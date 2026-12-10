import React from "react";
import { AbsoluteFill, Sequence, staticFile } from "remotion";
import { Audio } from "@remotion/media";
import type { Caption } from "@remotion/captions";
import {
  AtmosphereLayer,
  CinemaCaptions,
  CinemaStage,
  getTheme,
  WowCallout,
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
  themeName = "kurzgesagt-cosmos",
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
          <CinemaStage
            sceneIndex={idx}
            totalScenes={manifest.scenes.length}
            durationFrames={scene.durationFrames}
            theme={theme}
            zoomFrom={1.0}
            zoomTo={1.07}
          >
            <AtmosphereLayer seed={idx + 11} />
            <WowCallout
              text={manifest.title}
              subtext={scene.chapter}
              theme={theme}
              startFrame={4}
              y="46%"
            />
          </CinemaStage>
        </Sequence>
      ))}

      <CinemaCaptions captions={captions} theme={theme} />
    </AbsoluteFill>
  );
};
