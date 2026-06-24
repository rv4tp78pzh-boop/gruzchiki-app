/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,jsx}"],
  theme: {
    extend: {
      colors: {
        primary: "#2AABEE",
        app: "#0B0D12",
        surface: "#161922",
        surfaceAlt: "#1E222C",
        border: "#262B36",
        muted: "#8B94A3",
      },
    },
  },
  plugins: [],
};
