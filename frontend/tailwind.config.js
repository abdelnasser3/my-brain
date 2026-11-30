/** @type {import('tailwindcss').Config} */
const v = (name) => `rgb(var(--${name}) / <alpha-value>)`;
export default {
  darkMode: "class",
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      fontFamily: {
        sans: ['"Inter"', '"IBM Plex Sans Arabic"', "system-ui", "sans-serif"],
        arabic: ['"IBM Plex Sans Arabic"', '"Inter"', "system-ui", "sans-serif"],
      },
      colors: {
        bg: v("bg"),
        surface: v("surface"),
        muted: v("muted"),
        border: v("border"),
        fg: v("fg"),
        subtle: v("subtle"),
        primary: { DEFAULT: v("primary"), fg: v("primary-fg"), soft: v("primary-soft") },
        success: v("success"),
        warning: v("warning"),
        danger: v("danger"),
      },
      borderRadius: { xl: "0.875rem", "2xl": "1.125rem" },
      boxShadow: { card: "0 1px 2px rgb(0 0 0 / 0.04), 0 1px 8px rgb(0 0 0 / 0.04)" },
    },
  },
  plugins: [],
};
