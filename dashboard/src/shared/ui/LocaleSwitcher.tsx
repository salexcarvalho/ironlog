/**
 * LocaleSwitcher — minimal `<select>` to flip pt-BR/en.
 *
 * Drop-in for the user menu / topbar. PR 7.2 will style this and the rest
 * of the app once the string sweep lands.
 */
import { useTranslation } from 'react-i18next'
import { SUPPORTED_LOCALES, type SupportedLocale } from '../../i18n'

export function LocaleSwitcher({ className }: { className?: string }) {
  const { i18n, t } = useTranslation()
  const current = (i18n.resolvedLanguage ?? 'pt-BR') as SupportedLocale

  return (
    <label className={className ?? 'inline-flex items-center gap-2 text-sm text-fg-muted'}>
      <span className="sr-only">{t('language.label')}</span>
      <select
        value={current}
        onChange={(event) => {
          void i18n.changeLanguage(event.target.value)
        }}
        className="rounded-md border border-border bg-surface px-2 py-1 text-fg"
        aria-label={t('language.label')}
      >
        {SUPPORTED_LOCALES.map((locale) => (
          <option key={locale} value={locale}>
            {t(`language.${locale}`)}
          </option>
        ))}
      </select>
    </label>
  )
}
