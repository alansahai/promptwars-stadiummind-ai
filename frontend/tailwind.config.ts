import type { Config } from "tailwindcss";

const config: Config = {
  darkMode: "class",
  content: ["./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        surface: {
          DEFAULT: "hsl(222 47% 6%)",
          raised: "hsl(222 40% 9%)",
          overlay: "hsl(222 36% 12%)",
          border: "hsl(220 26% 18%)",
        },
        brand: {
          DEFAULT: "hsl(217 91% 60%)",
          soft: "hsl(217 91% 60% / 0.15)",
        },
        pitch: "hsl(152 60% 42%)",
        caution: "hsl(38 92% 55%)",
        danger: "hsl(0 84% 60%)",
      },
      fontFamily: {
        sans: ["var(--font-sans)", "system-ui", "sans-serif"],
        mono: ["var(--font-mono)", "monospace"],
      },
      keyframes: {
        pulseSoft: { "0%,100%": { opacity: "1" }, "50%": { opacity: "0.55" } },
      },
      animation: { pulseSoft: "pulseSoft 2.4s ease-in-out infinite" },
    },
  },
  plugins: [],
};

export default config;
