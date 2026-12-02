import type { Config } from "tailwindcss";

const config: Config = {
  content: [
    "./src/pages/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/components/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/app/**/*.{js,ts,jsx,tsx,mdx}",
  ],
  theme: {
    extend: {
      fontFamily: {
        sans: ["var(--font-nunito)", "ui-rounded", "Segoe UI", "system-ui", "sans-serif"],
        display: ["var(--font-fredoka)", "ui-rounded", "Segoe UI", "system-ui", "sans-serif"],
      },
      keyframes: {
        floatSlow: {
          "0%, 100%": { transform: "translateY(0px)" },
          "50%": { transform: "translateY(-5px)" },
        },
        zzzDrift: {
          "0%": { transform: "translate(0px, 0px) scale(0.85)", opacity: "0" },
          "30%": { opacity: "1" },
          "100%": { transform: "translate(10px, -16px) scale(1.15)", opacity: "0" },
        },
        popIn: {
          "0%": { transform: "scale(0.86)", opacity: "0" },
          "100%": { transform: "scale(1)", opacity: "1" },
        },
      },
      animation: {
        "float-slow": "floatSlow 3s ease-in-out infinite",
        "zzz-drift": "zzzDrift 2.2s ease-out infinite",
        "pop-in": "popIn 0.22s cubic-bezier(0.22, 1, 0.36, 1)",
      },
    },
  },
  plugins: [],
};

export default config;
