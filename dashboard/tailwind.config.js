/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  // Theme switching is driven by the `data-theme="dark"` attribute that
  // ThemeProvider sets on <html> (see src/shared/theme/ThemeProvider.tsx).
  darkMode: ['selector', '[data-theme="dark"]'],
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
        // Semantic tokens (platform-v2 #4). Component sweeps in PRs 4.2-4.4
        // will replace literal `bg-white|gray-…|slate-…|zinc-…` classes with
        // these.
        bg: 'var(--color-bg)',
        surface: 'var(--color-surface)',
        'surface-muted': 'var(--color-surface-muted)',
        fg: 'var(--color-fg)',
        'fg-muted': 'var(--color-fg-muted)',
        'fg-subtle': 'var(--color-fg-subtle)',
        border: 'var(--color-border)',
        'border-strong': 'var(--color-border-strong)',
        accent: {
          DEFAULT: 'var(--color-accent)',
          fg: 'var(--color-accent-fg)',
        },
        success: 'var(--color-success)',
        warning: 'var(--color-warning)',
        danger: 'var(--color-danger)',
        info: 'var(--color-info)',
      },
    },
  },
  plugins: [],
}
