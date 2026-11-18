import type { Config } from "tailwindcss";

const config: Config = {
  content: [
    "./src/pages/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/components/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/app/**/*.{js,ts,jsx,tsx,mdx}",
  ],
  theme: {
    extend: {
      colors: {
        // `*-base` hex aliases exist because Tailwind 3 cannot apply opacity modifiers
        // (e.g. `/80`) to `var(--…)` colours. Values mirror globals.css exactly.
        paper: {
          DEFAULT: "var(--color-paper)",
          base: "#F6F4EE",
          2: "#EFEBE2", // deeper paper band for section rhythm
        },
        surface: "var(--color-surface)",
        rule: {
          DEFAULT: "var(--color-rule)",
          warm: "#DCD6C9", // decorative hairline on paper
        },
        ink: {
          DEFAULT: "var(--color-ink)",
          950: "#0B1416", // deep ink — matches the duotone photography's black point
          900: "#111D20",
          800: "#1A272B",
        },
        muted: "var(--color-muted)",
        mist: "#A7B0AC", // secondary text on ink (8.4:1)
        verdigris: {
          DEFAULT: "var(--color-verdigris)",
          hover: "var(--color-verdigris-hover)",
          deep: "#186358", // accent text on paper bands (≥ 5.9:1)
          bright: "#7CC4B3", // accent on ink (9.2:1)
        },
        sage: "var(--color-sage)",
        amber: {
          DEFAULT: "var(--color-amber)",
          base: "#B45309",
          soft: "#E7B46B", // caution on ink (9.9:1)
        },
        vermilion: {
          DEFAULT: "var(--color-vermilion)",
          deep: "#B91C1C", // DESIGN.md v1.1 value — 5.9:1 on paper (the shared var is 4.39:1)
          soft: "#F2998F", // mismatch on ink (8.6:1)
        },
      },
      fontFamily: {
        sans: ["var(--font-sans)", "Inter", "-apple-system", "BlinkMacSystemFont", "Segoe UI", "sans-serif"],
        display: ["var(--font-display)", "Georgia", "Times New Roman", "serif"],
        text: ["var(--font-text)", "system-ui", "-apple-system", "Segoe UI", "sans-serif"],
        code: ["var(--font-code)", "ui-monospace", "SFMono-Regular", "Menlo", "monospace"],
      },
    },
  },
  plugins: [],
};
export default config;
