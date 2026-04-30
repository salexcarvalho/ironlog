/**
 * ThemeToggle — minimal toggle button that flips light/dark.
 *
 * Drop-in for the topbar / user menu. PRs 4.2-4.4 will style this with
 * semantic tokens once the sweep replaces literal color classes.
 */
import { useTheme } from '../theme/ThemeProvider'

export function ThemeToggle({ className }: { className?: string }) {
  const { theme, toggleTheme } = useTheme()
  const label = theme === 'dark' ? 'Ativar tema claro' : 'Ativar tema escuro'

  return (
    <button
      type="button"
      onClick={toggleTheme}
      title={label}
      aria-label={label}
      aria-pressed={theme === 'dark'}
      className={
        className ??
        'inline-flex h-9 w-9 items-center justify-center rounded-md border border-border text-fg-muted hover:text-fg hover:border-border-strong transition-colors'
      }
    >
      {theme === 'dark' ? '☀️' : '🌙'}
    </button>
  )
}
