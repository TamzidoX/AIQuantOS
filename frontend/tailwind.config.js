/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  darkMode: "class",
  theme: {
    extend: {
      colors: {
        surface: {
          DEFAULT: "#0f1419",
          elevated: "#1a2332",
          border: "#2d3748",
        },
        accent: {
          DEFAULT: "#3b82f6",
          muted: "#1e40af",
        },
      },
    },
  },
  plugins: [],
};
