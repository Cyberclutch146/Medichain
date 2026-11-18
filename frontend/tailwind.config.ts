import type { Config } from "tailwindcss";

/** Shared token → alpha-capable colour (channels live in globals.css). Enables `bg-ink/30` etc. */
const channel = (name: string) => `rgb(var(--color-${name}-rgb) / <alpha-value>)`;

const config: Config = {
  content: [
    "./src/pages/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/components/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/app/**/*.{js,ts,jsx,tsx,mdx}",
  ],
  theme: {
    extend: {
      colors: {
        paper: {
          DEFAULT: channel("paper"),
          2: "#EFEBE2", // deeper paper band for section rhythm
        },
        surface: channel("surface"),
        rule: {
          DEFAULT: channel("rule"),
          warm: "#DCD6C9", // decorative hairline on paper
        },
        ink: {
          DEFAULT: channel("ink"),
          950: "#0B1416", // deep ink — matches the duotone photography's black point
          900: "#111D20",
          800: "#1A272B",
        },
        muted: channel("muted"),
        mist: "#A7B0AC", // secondary text on ink (8.4:1)
        verdigris: {
          DEFAULT: channel("verdigris"),
          hover: channel("verdigris-hover"),
          deep: "#186358", // accent text on paper bands (≥ 5.9:1)
          bright: "#7CC4B3", // accent on ink (9.2:1)
        },
        sage: channel("sage"),
        amber: {
          DEFAULT: channel("amber"),
          deep: "#92400E", // text on amber tints (6.2:1 on amber/10)
          soft: "#E7B46B", // caution on ink (9.9:1)
        },
        vermilion: {
          DEFAULT: channel("vermilion"),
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
