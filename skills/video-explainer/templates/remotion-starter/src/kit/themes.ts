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
  coral: string;
  violet: string;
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
  "kurzgesagt-cosmos": {
    name: "kurzgesagt-cosmos",
    isDark: true,
    bg: "#0A0620",
    bgSecondary: "#180C3D",
    surface: "rgba(22, 12, 54, 0.85)",
    surfaceBorder: "rgba(0, 229, 255, 0.25)",
    text: "#FFFFFF",
    textMuted: "#C4B5FD",
    accent: "#00E5FF",
    accentSecondary: "#FF4D8D",
    accentWarm: "#FFD166",
    coral: "#FF6B4A",
    violet: "#7C3AED",
    stroke: "#F8FAFC",
    grid: "rgba(167, 139, 250, 0.07)",
    captionBg: "rgba(10, 6, 32, 0.0)",
    captionText: "#FFFFFF",
    captionHighlight: "#FFE066",
    fontDisplay: "Space Grotesk, Inter, Liberation Sans, DejaVu Sans, system-ui, sans-serif",
    fontBody: "Inter, Liberation Sans, DejaVu Sans, system-ui, sans-serif",
    fontMono: "JetBrains Mono, DejaVu Sans Mono, monospace",
  },
  "kurzgesagt-bio": {
    name: "kurzgesagt-bio",
    isDark: true,
    bg: "#041822",
    bgSecondary: "#0A2B3C",
    surface: "rgba(8, 36, 52, 0.85)",
    surfaceBorder: "rgba(56, 189, 248, 0.26)",
    text: "#FFFFFF",
    textMuted: "#99F6E4",
    accent: "#22D3EE",
    accentSecondary: "#FB7185",
    accentWarm: "#FBBF24",
    coral: "#FF6B6B",
    violet: "#A855F7",
    stroke: "#F0FDFA",
    grid: "rgba(45, 212, 191, 0.06)",
    captionBg: "rgba(4, 24, 34, 0.0)",
    captionText: "#FFFFFF",
    captionHighlight: "#FFE066",
    fontDisplay: "Space Grotesk, Inter, Liberation Sans, DejaVu Sans, system-ui, sans-serif",
    fontBody: "Inter, Liberation Sans, DejaVu Sans, system-ui, sans-serif",
    fontMono: "JetBrains Mono, DejaVu Sans Mono, monospace",
  },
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
    coral: "#E11D48",
    violet: "#6D28D9",
    stroke: "#1E293B",
    grid: "rgba(18, 24, 38, 0.06)",
    captionBg: "rgba(15, 23, 42, 0.88)",
    captionText: "#F8FAFC",
    captionHighlight: "#FBBF24",
    fontDisplay: "Space Grotesk, Inter, Liberation Sans, system-ui, sans-serif",
    fontBody: "Inter, Liberation Sans, system-ui, sans-serif",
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
    coral: "#F97316",
    violet: "#8B5CF6",
    stroke: "#E2E8F0",
    grid: "rgba(148, 163, 184, 0.08)",
    captionBg: "rgba(9, 13, 22, 0.90)",
    captionText: "#F1F5F9",
    captionHighlight: "#FBBF24",
    fontDisplay: "Space Grotesk, Inter, Liberation Sans, system-ui, sans-serif",
    fontBody: "Inter, Liberation Sans, system-ui, sans-serif",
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
    coral: "#FB7185",
    violet: "#C084FC",
    stroke: "#F5E6D3",
    grid: "rgba(245, 222, 195, 0.07)",
    captionBg: "rgba(20, 16, 14, 0.90)",
    captionText: "#FAF5EE",
    captionHighlight: "#FB923C",
    fontDisplay: "Space Grotesk, Inter, Liberation Sans, system-ui, sans-serif",
    fontBody: "Inter, Liberation Sans, system-ui, sans-serif",
    fontMono: "JetBrains Mono, monospace",
  },
};

export function getTheme(name: ThemeName = "kurzgesagt-cosmos"): VideoTheme {
  return THEMES[name] ?? THEMES["kurzgesagt-cosmos"];
}
