export type GlowTheme = {
  fromColor: string;
  toColor: string;
  baseColor: string;
  glowOpacity?: number;
  glowBlurClassName?: string;
};

export const glowThemes = {
  // Your current default (teal + violet)
  tealViolet: {
    fromColor: "#00f5ff",
    toColor: "#a855f7",
    baseColor: "#141316",
    glowOpacity: 0.6,
    glowBlurClassName: "blur-xl",
  },

  // 🌌 Midnight Aurora (recommended)
  aurora: {
    fromColor: "#7DD3FC",
    toColor: "#A78BFA",
    baseColor: "#05070F",
    glowOpacity: 0.55,
    glowBlurClassName: "blur-2xl",
  },

  // 🌿 Graphite + Mint (very clean)
  mintGraphite: {
    fromColor: "#5EEAD4",
    toColor: "#22D3EE",
    baseColor: "#0A0A0B",
    glowOpacity: 0.5,
    glowBlurClassName: "blur-xl",
  },

  // 🔥 Charcoal + Ember (bold)
  ember: {
    fromColor: "#FB7185",
    toColor: "#F97316",
    baseColor: "#0B0B0D",
    glowOpacity: 0.55,
    glowBlurClassName: "blur-xl",
  },
} as const;

export type GlowThemeName = keyof typeof glowThemes;
