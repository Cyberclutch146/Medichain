import type { Config } from "tailwindcss";

/** Shared token → alpha-capable colour (channels live in globals.css). Enables `bg-ink/30` etc. */
const channel = (name: string) => `rgb(var(--color-${name}-rgb) / <alpha-value>)`;

const config: Config = {
  content: [
    "./src/pages/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/components/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/app/**/*.{js,ts,jsx,tsx,mdx}",
  ],
  future: {
    // `hover:` only applies on devices that can hover, so taps never leave sticky hover states.
    hoverOnlyWhenSupported: true,
  },
  theme: {
    extend: {
      colors: {
        paper: {
          DEFAULT: channel("paper"),
          2: channel("paper-2"),
        },
        surface: channel("surface"),
        rule: {
          DEFAULT: channel("rule"),
          warm: channel("rule-warm"),
          strong: channel("rule-strong"),
        },
        ink: {
          DEFAULT: channel("ink"),
          950: channel("ink-950"),
          900: channel("ink-900"),
          800: channel("ink-800"),
        },
        muted: channel("muted"),
        mist: channel("mist"),
        verdigris: {
          DEFAULT: channel("verdigris"),
          hover: channel("verdigris-hover"),
          deep: channel("verdigris-hover"),
          bright: channel("verdigris-bright"),
        },
        sage: channel("sage"),
        amber: {
          DEFAULT: channel("amber"),
          deep: channel("amber-deep"),
          soft: channel("amber-soft"),
        },
        vermilion: {
          DEFAULT: channel("vermilion"),
          deep: channel("vermilion"),
          soft: channel("vermilion-soft"),
        },
      },
      fontSize: {
        // DESIGN.md text floor: nothing below 13px.
        xs: ["0.8125rem", { lineHeight: "1.125rem" }],
      },
      fontFamily: {
        sans: ["var(--font-sans)"],
        display: ["var(--font-display)", "Georgia", "Times New Roman", "serif"],
        text: ["var(--font-text)", "system-ui", "-apple-system", "Segoe UI", "sans-serif"],
        code: ["var(--font-code)", "ui-monospace", "SFMono-Regular", "Menlo", "monospace"],
      },
      transitionDuration: {
        instant: "var(--motion-duration-instant)",
        quick: "var(--motion-duration-quick)",
        standard: "var(--motion-duration-standard)",
        deliberate: "var(--motion-duration-deliberate)",
      },
      transitionTimingFunction: {
        enter: "var(--motion-ease-enter)",
        move: "var(--motion-ease-move)",
        sheet: "var(--motion-ease-sheet)",
        standard: "var(--motion-ease-standard)",
      },
    },
  },
  plugins: [],
};
export default config;
