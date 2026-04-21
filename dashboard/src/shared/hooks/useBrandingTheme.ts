import { useEffect, useMemo } from 'react'
import { useQuery } from '@tanstack/react-query'
import { api } from '../../infra/api'
import { BrandingPayload, BRANDING_DEFAULTS, resolveBrandingTheme } from '../theme/branding'

export const BRANDING_CACHE_KEY = 'branding_cache_v2'
const DEFAULT_FAVICON = '/brand-fallback.svg'

function readCachedBranding(): BrandingPayload | null {
  try {
    const raw = localStorage.getItem(BRANDING_CACHE_KEY)
    if (!raw) return null
    return JSON.parse(raw) as BrandingPayload
  } catch {
    return null
  }
}

function writeCachedBranding(payload: BrandingPayload | null) {
  try {
    if (!payload) {
      localStorage.removeItem(BRANDING_CACHE_KEY)
      return
    }
    localStorage.setItem(BRANDING_CACHE_KEY, JSON.stringify(payload))
  } catch {
    // no-op
  }
}

export function useBrandingTheme() {
  const cached = useMemo(() => readCachedBranding(), [])

  const query = useQuery({
    queryKey: ['branding-v2'],
    queryFn: async () => {
      const res = await api.get('/management/branding')
      return (res.data ?? null) as BrandingPayload | null
    },
    retry: 0,
    staleTime: 1000 * 60 * 2,
  })

  const source = query.data ?? cached
  const theme = resolveBrandingTheme(source)

  useEffect(() => {
    writeCachedBranding(query.data ?? null)
  }, [query.data])

  useEffect(() => {
    const root = document.documentElement
    root.style.setProperty('--brand-primary', theme.primary)
    root.style.setProperty('--brand-primary-dark', theme.primaryDark)
    root.style.setProperty('--brand-secondary', theme.secondary)

    document.title = `${theme.appName} Dashboard`

    // Dynamic favicon — use favicon_url if available, fallback to logo or default SVG
    let favicon = document.querySelector<HTMLLinkElement>("link[rel='icon']")
    if (!favicon) {
      favicon = document.createElement('link')
      favicon.rel = 'icon'
      document.head.appendChild(favicon)
    }

    const faviconSrc = theme.faviconUrl || theme.dashboardLogoUrl || DEFAULT_FAVICON
    if (faviconSrc.endsWith('.svg')) {
      favicon.type = 'image/svg+xml'
    } else if (faviconSrc.endsWith('.png')) {
      favicon.type = 'image/png'
    }
    favicon.href = faviconSrc
  }, [theme.appName, theme.dashboardLogoUrl, theme.faviconUrl, theme.primary, theme.primaryDark, theme.secondary])

  // Dispatch event for live-reload of components
  useEffect(() => {
    if (query.data) {
      window.dispatchEvent(new CustomEvent('branding-updated', { detail: query.data }))
    }
  }, [query.data])

  return {
    ...query,
    theme: query.data || cached ? theme : BRANDING_DEFAULTS,
  }
}
