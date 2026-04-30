/**
 * i18next bootstrap (platform-v2 #7).
 *
 * Provides pt-BR (default) and en namespaces. The full string sweep across
 * feature folders happens in PR 7.2; backend error codes in PR 7.3.
 *
 * Key naming convention: `feature.section.key` (see docs/platform-v2/07-i18n.md).
 */
import i18n from 'i18next'
import { initReactI18next } from 'react-i18next'
import LanguageDetector from 'i18next-browser-languagedetector'

import ptBRCommon from './locales/pt-BR/common.json'
import enCommon from './locales/en/common.json'

export const SUPPORTED_LOCALES = ['pt-BR', 'en'] as const
export type SupportedLocale = (typeof SUPPORTED_LOCALES)[number]

export const LOCALE_STORAGE_KEY = 'ironlog_locale_v1'

export const resources = {
  'pt-BR': { common: ptBRCommon },
  en: { common: enCommon },
} as const

void i18n
  .use(LanguageDetector)
  .use(initReactI18next)
  .init({
    resources,
    fallbackLng: 'pt-BR',
    supportedLngs: [...SUPPORTED_LOCALES],
    defaultNS: 'common',
    ns: ['common'],
    interpolation: { escapeValue: false }, // React already escapes
    detection: {
      order: ['localStorage', 'navigator', 'htmlTag'],
      caches: ['localStorage'],
      lookupLocalStorage: LOCALE_STORAGE_KEY,
    },
    returnNull: false,
  })

// Keep <html lang="..."> in sync with the active locale so screen readers
// and other assistive tech announce content in the right language. The
// initial value in index.html is "pt-BR"; this updates it after detection
// and on every runtime locale change.
function syncHtmlLang(lng: string): void {
  if (typeof document === 'undefined') return
  document.documentElement.setAttribute('lang', lng)
}

if (i18n.isInitialized) {
  syncHtmlLang(i18n.resolvedLanguage ?? i18n.language ?? 'pt-BR')
} else {
  i18n.on('initialized', () => {
    syncHtmlLang(i18n.resolvedLanguage ?? i18n.language ?? 'pt-BR')
  })
}
i18n.on('languageChanged', syncHtmlLang)

export default i18n
