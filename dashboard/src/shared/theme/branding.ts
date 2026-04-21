export interface BrandingPayload {
  app_name?: string | null
  gym_name?: string | null
  primary_color_hex?: string | null
  secondary_color_hex?: string | null
  logo_url?: string | null
  support_url?: string | null
  onboarding_message?: string | null
  // Dashboard assets
  dashboard_logo_url?: string | null
  dashboard_logo_2x_url?: string | null
  favicon_url?: string | null
  // App assets
  app_logo_url?: string | null
  app_logo_2x_url?: string | null
  app_icon_1024_url?: string | null
  app_icon_192_url?: string | null
  app_icon_512_url?: string | null
  app_adaptive_bg_url?: string | null
  app_adaptive_fg_url?: string | null
  // Versioning
  brand_version?: string | null
}

export interface BrandingTheme {
  appName: string
  gymName: string
  primary: string
  primaryDark: string
  secondary: string
  // Dashboard
  logoUrl: string | null          // legacy
  dashboardLogoUrl: string | null
  dashboardLogo2xUrl: string | null
  faviconUrl: string | null
  // App
  appLogoUrl: string | null
  appLogo2xUrl: string | null
  appIcon1024Url: string | null
  appIcon192Url: string | null
  appIcon512Url: string | null
  appAdaptiveBgUrl: string | null
  appAdaptiveFgUrl: string | null
  // Versioning
  brandVersion: string
  // Other
  supportUrl: string | null
  onboardingMessage: string
}

const HEX_REGEX = /^#([A-Fa-f0-9]{6})$/

export const BRANDING_DEFAULTS: BrandingTheme = {
  appName: 'IronLog',
  gymName: 'IronLog',
  primary: '#FF6B35',
  primaryDark: '#E55A25',
  secondary: '#0B1220',
  logoUrl: null,
  dashboardLogoUrl: null,
  dashboardLogo2xUrl: null,
  faviconUrl: null,
  appLogoUrl: null,
  appLogo2xUrl: null,
  appIcon1024Url: null,
  appIcon192Url: null,
  appIcon512Url: null,
  appAdaptiveBgUrl: null,
  appAdaptiveFgUrl: null,
  brandVersion: 'v1',
  supportUrl: null,
  onboardingMessage: '',
}

export function normalizeHex(color?: string | null, fallback = '#FF6B35'): string {
  if (!color) return fallback
  const normalized = color.trim()
  return HEX_REGEX.test(normalized) ? normalized.toUpperCase() : fallback
}

function clamp(value: number): number {
  return Math.max(0, Math.min(255, value))
}

export function darkenHex(color: string, factor = 0.14): string {
  const normalized = normalizeHex(color, BRANDING_DEFAULTS.primary)
  const num = parseInt(normalized.slice(1), 16)
  const r = clamp(Math.round(((num >> 16) & 0xff) * (1 - factor)))
  const g = clamp(Math.round(((num >> 8) & 0xff) * (1 - factor)))
  const b = clamp(Math.round((num & 0xff) * (1 - factor)))
  return `#${[r, g, b].map((n) => n.toString(16).padStart(2, '0')).join('').toUpperCase()}`
}

export function resolveBrandingTheme(payload?: BrandingPayload | null): BrandingTheme {
  const primary = normalizeHex(payload?.primary_color_hex, BRANDING_DEFAULTS.primary)
  const secondary = normalizeHex(payload?.secondary_color_hex, BRANDING_DEFAULTS.secondary)
  return {
    appName: payload?.app_name?.trim() || BRANDING_DEFAULTS.appName,
    gymName: payload?.gym_name?.trim() || BRANDING_DEFAULTS.gymName,
    primary,
    primaryDark: darkenHex(primary),
    secondary,
    // Legacy
    logoUrl: payload?.logo_url?.trim() || null,
    // Dashboard
    dashboardLogoUrl: payload?.dashboard_logo_url?.trim() || null,
    dashboardLogo2xUrl: payload?.dashboard_logo_2x_url?.trim() || null,
    faviconUrl: payload?.favicon_url?.trim() || null,
    // App
    appLogoUrl: payload?.app_logo_url?.trim() || null,
    appLogo2xUrl: payload?.app_logo_2x_url?.trim() || null,
    appIcon1024Url: payload?.app_icon_1024_url?.trim() || null,
    appIcon192Url: payload?.app_icon_192_url?.trim() || null,
    appIcon512Url: payload?.app_icon_512_url?.trim() || null,
    appAdaptiveBgUrl: payload?.app_adaptive_bg_url?.trim() || null,
    appAdaptiveFgUrl: payload?.app_adaptive_fg_url?.trim() || null,
    // Versioning
    brandVersion: payload?.brand_version?.trim() || 'v1',
    // Other
    supportUrl: payload?.support_url?.trim() || null,
    onboardingMessage: payload?.onboarding_message?.trim() || '',
  }
}

