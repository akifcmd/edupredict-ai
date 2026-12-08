import type { Config } from "tailwindcss";

const config: Config = {
  content: [
    "./app/**/*.{js,ts,jsx,tsx,mdx}",
    "./components/**/*.{js,ts,jsx,tsx,mdx}",
    "./hooks/**/*.{js,ts,jsx,tsx,mdx}",
    "./lib/**/*.{js,ts,jsx,tsx,mdx}",
  ],
  theme: {
    extend: {
      colors: {
        navy: {
          50: "#EEF4FB",
          100: "#D5E3F5",
          200: "#ADC8EB",
          300: "#7DA7DC",
          400: "#4A80C4",
          500: "#245796",
          600: "#183F70",
          700: "#122E54",
          800: "#0F2547",
          900: "#0A1931",
        },
      },
      boxShadow: {
        card: "0 1px 3px 0 rgba(15, 37, 71, 0.06), 0 1px 2px -1px rgba(15, 37, 71, 0.04)",
        elevated: "0 10px 25px -5px rgba(15, 37, 71, 0.08), 0 8px 10px -6px rgba(15, 37, 71, 0.04)",
      },
    },
  },
  plugins: [],
};
export default config;
