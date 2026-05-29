/** @type {import('tailwindcss').Config} */
module.exports = {
  content: ["./app/web/templates/**/*.html", "./static/js/**/*.js"],
  darkMode: "class",
  theme: {
    extend: {
      fontFamily: {
        sans: ["Inter", "system-ui", "sans-serif"],
        serif: ["Lora", "Georgia", "serif"],
      },
      colors: {
        // Brand palette — inchiostro su pergamena
        ink: {
          50:  "#f8f7f4",
          100: "#efeee9",
          200: "#d8d6cc",
          300: "#b8b4a6",
          400: "#918c7c",
          500: "#736d5d",
          600: "#5e5848",
          700: "#4c4739",
          800: "#3e3a2e",
          900: "#2d2a22",
          950: "#1a1915",
        },
        spark: {
          50:  "#fffbeb",
          100: "#fef3c7",
          200: "#fde68a",
          300: "#fcd34d",
          400: "#fbbf24",
          500: "#f59e0b",
          600: "#d97706",
          700: "#b45309",
          800: "#92400e",
          900: "#78350f",
        },
        surface: {
          light: "#fafaf7",
          dark:  "#0d1117",
        },
      },
      typography: (theme) => ({
        DEFAULT: {
          css: {
            fontFamily: theme("fontFamily.serif").join(", "),
            lineHeight: "1.8",
            color: theme("colors.ink.800"),
            "a.wiki-link": {
              color: theme("colors.spark.700"),
              textDecoration: "underline",
              textDecorationColor: theme("colors.spark.300"),
              fontWeight: "inherit",
              "&:hover": {
                color: theme("colors.spark.800"),
                textDecorationColor: theme("colors.spark.500"),
              },
            },
            "h2, h3, h4": {
              color: theme("colors.ink.900"),
            },
          },
        },
        invert: {
          css: {
            color: theme("colors.ink.200"),
            "h2, h3, h4": {
              color: theme("colors.ink.50"),
            },
            "a.wiki-link": {
              color: theme("colors.spark.400"),
              textDecorationColor: theme("colors.spark.700"),
              "&:hover": {
                color: theme("colors.spark.300"),
              },
            },
          },
        },
      }),
    },
  },
  plugins: [require("@tailwindcss/typography")],
}
