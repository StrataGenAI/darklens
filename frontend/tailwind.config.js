/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      colors: {
        dark: {
          bg: '#0a0a0b',
          surface: '#111113',
          border: '#1e1e22',
          sidebar: '#0f0f10',
        },
        accent: {
          DEFAULT: '#7c5cfc',
          hover: '#6b4fdb',
          light: '#9b80ff',
        },
        text: {
          primary: '#e8e8ea',
          secondary: '#888892',
        },
        threat: {
          critical: '#ef4444',
          high: '#f59e0b',
          medium: '#eab308',
          low: '#22c55e',
          info: '#6b7280',
        },
      },
    },
  },
  plugins: [],
}
