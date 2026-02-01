/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        primary: {
          dark: '#0A0E27',
          blue: '#2E5BFF',
        },
        success: '#00D448',
        danger: '#FF3B69',
        warning: '#FFB800',
        neutral: '#8B93A7',
      },
    },
  },
  plugins: [],
}
