/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        primary: '#FA320A',
        secondary: '#16A34A',
        accent: '#FFC500',
      }
    },
  },
  plugins: [],
}
