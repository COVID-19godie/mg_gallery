import type { Config } from "tailwindcss";

const config: Config = {
  content: ["./app/**/*.{ts,tsx}", "./components/**/*.{ts,tsx}", "./lib/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        cyanInk: "#0ff5d8",
        rustGlow: "#d4692f",
        cobalt: "#13264e",
        pitch: "#090d13",
      },
    },
  },
  plugins: [],
};

export default config;
