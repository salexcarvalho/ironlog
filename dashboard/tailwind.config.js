/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  darkMode: 'class',
  theme: {
    extend: {
      colors: {
        brand: {
          primary: 'var(--brand-primary)',
          secondary: 'var(--brand-secondary)',
          'primary-dark': 'var(--brand-primary-dark)',
        },
        orange: {
          DEFAULT: '#FF6B35',
          light: '#FF8F5E',
          dark: '#E55A25',
        },
      },
    },
  },
  plugins: [],
}
