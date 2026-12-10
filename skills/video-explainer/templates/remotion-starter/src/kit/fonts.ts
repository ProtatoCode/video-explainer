import { loadFont as loadSpaceGrotesk } from "@remotion/google-fonts/SpaceGrotesk";
import { loadFont as loadInter } from "@remotion/google-fonts/Inter";
import { loadFont as loadJetBrainsMono } from "@remotion/google-fonts/JetBrainsMono";

let loaded = false;

export function ensureFontsLoaded(): void {
  if (loaded) {
    return;
  }
  loaded = true;
  loadSpaceGrotesk("normal", {
    weights: ["500", "600", "700"],
    subsets: ["latin"],
  });
  loadInter("normal", {
    weights: ["400", "600", "700"],
    subsets: ["latin"],
  });
  loadJetBrainsMono("normal", {
    weights: ["500", "700"],
    subsets: ["latin"],
  });
}
