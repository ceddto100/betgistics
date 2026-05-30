import type { Config } from "tailwindcss";

const config: Config = {
  content: [
    "./app/**/*.{js,ts,jsx,tsx,mdx}",
    "./components/**/*.{js,ts,jsx,tsx,mdx}",
  ],
  theme: {
    extend: {
      colors: {
        // Calm, analytical palette -- this is a disciplined analytics tool,
        // not a neon gambling app.
        ink: {
          950: "#0b1120",
          900: "#0f172a",
          800: "#1e293b",
          700: "#334155",
        },
        brand: {
          DEFAULT: "#2563eb",
          soft: "#3b82f6",
        },
        over: "#16a34a",
        under: "#dc2626",
        nobet: "#64748b",
      },
    },
  },
  plugins: [],
};

export default config;
