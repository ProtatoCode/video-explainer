import type { ThemeName } from "../types";

export interface VideoTheme {
  name: ThemeName;
  isDark: boolean;
  bg: string;
  bgSecondary: string;
  surface: string;
  surfaceBorder: string;
  text: string;
  textMuted: string;
  accent: string;
  accentSecondary: string;
  accentWarm: string;
  stroke: string;
  grid: string;
  captionBg: string;
  captionText: string;
  captionHighlight: string;
  fontDisplay: string;
  fontBody: string;
  fontMono: string;
}

export const THEMES: Record<ThemeName, VideoTheme> = {
  "editorial-paper": {
    name: "editorial-paper",
    isDark: false,
    bg: "#F8F6F1",
    bgSecondary: "#EFECE4",
    surface: "#FFFFFF",
    surfaceBorder: "rgba(18, 24, 38, 0.14)",
    text: "#121826",
    textMuted: "#4B5565",
    accent: "#1D4ED8",
    accentSecondary: "#0F766E",
    accentWarm: "#D97706",
    stroke: "#1E293B",
    grid: "rgba(18, 24, 38, 0.06)",
    captionBg: "rgba(15, 23, 42, 0.88)",
    captionText: "#F8FAFC",
    captionHighlight: "#FBBF24",
    fontDisplay: "Space Grotesk, Inter, system-ui, sans-serif",
    fontBody: "Inter, system-ui, sans-serif",
    fontMono: "JetBrains Mono, monospace",
  },
  "midnight-slate": {
    name: "midnight-slate",
    isDark: true,
    bg: "#090D16",
    bgSecondary: "#111827",
    surface: "rgba(22, 31, 48, 0.88)",
    surfaceBorder: "rgba(148, 163, 184, 0.22)",
    text: "#F8FAFC",
    textMuted: "#94A3B8",
    accent: "#38BDF8",
    accentSecondary: "#A78BFA",
    accentWarm: "#F59E0B",
    stroke: "#E2E8F0",
    grid: "rgba(148, 163, 184, 0.08)",
    captionBg: "rgba(9, 13, 22, 0.90)",
    captionText: "#F1F5F9",
    captionHighlight: "#FBBF24",
    fontDisplay: "Space Grotesk, Inter, system-ui, sans-serif",
    fontBody: "Inter, system-ui, sans-serif",
    fontMono: "JetBrains Mono, monospace",
  },
  "studio-warm": {
    name: "studio-warm",
    isDark: true,
    bg: "#161210",
    bgSecondary: "#221C18",
    surface: "rgba(38, 31, 27, 0.90)",
    surfaceBorder: "rgba(245, 222, 195, 0.18)",
    text: "#FAF5EE",
    textMuted: "#C8B8A6",
    accent: "#F97316",
    accentSecondary: "#14B8A6",
    accentWarm: "#FACC15",
    stroke: "#F5E6D3",
    grid: "rgba(245, 222, 195, 0.07)",
    captionBg: "rgba(20, 16, 14, 0.90)",
    captionText: "#FAF5EE",
    captionHighlight: "#FB923C",
    fontDisplay: "Space Grotesk, Inter, system-ui, sans-serif",
    fontBody: "Inter, system-ui, sans-serif",
    fontMono: "JetBrains Mono, monospace",
  },
};

export function getTheme(name: ThemeName = "editorial-paper"): VideoTheme {
  return THEMES[name] ?? THEMES["editorial-paper"];
}
