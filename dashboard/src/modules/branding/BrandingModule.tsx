import { useEffect, useMemo, useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { api } from '../../infra/api'
import { normalizeHex } from '../../shared/theme/branding'

// ── Types ─────────────────────────────────────────────────────

type BrandingPayload = {
  app_name?: string | null
  gym_name?: string | null
  primary_color_hex?: string | null
  secondary_color_hex?: string | null
  logo_url?: string | null
  dashboard_logo_url?: string | null
  dashboard_logo_2x_url?: string | null
  favicon_url?: string | null
  app_logo_url?: string | null
  app_logo_2x_url?: string | null
  app_icon_1024_url?: string | null
  app_icon_192_url?: string | null
  app_icon_512_url?: string | null
  app_adaptive_bg_url?: string | null
  app_adaptive_fg_url?: string | null
  brand_version?: string | null
  support_url?: string | null
  onboarding_message?: string | null
  is_active?: boolean
}

type Tab = 'identity' | 'dashboard' | 'app' | 'preview' | 'advanced'

const TABS: { key: Tab; label: string; icon: string }[] = [
  { key: 'identity', label: 'Identidade Visual', icon: '🎨' },
  { key: 'dashboard', label: 'Logo do Dashboard', icon: '🖥️' },
  { key: 'app', label: 'Ícones do App', icon: '📱' },
  { key: 'preview', label: 'Preview', icon: '👁️' },
  { key: 'advanced', label: 'Avançado', icon: '⚙️' },
]

const DEFAULTS = {
  primary: '#FF6B35',
  secondary: '#0B1220',
}

// ── Sub-components ────────────────────────────────────────────

function ImagePreview({ src, size = 64, label }: { src: string | null; size?: number; label?: string }) {
  if (!src) return null
  return (
    <div className="flex flex-col items-center gap-1">
      <img
        src={src}
        alt={label || 'Preview'}
        className="rounded-lg object-cover bg-zinc-800"
        style={{ width: size, height: size }}
        onError={(e) => {
          ;(e.target as HTMLImageElement).style.display = 'none'
        }}
      />
      {label && <span className="text-xs text-zinc-500">{label}</span>}
    </div>
  )
}

function AssetUploadButton({
  label,
  accept,
  onFileSelected,
  disabled,
}: {
  label: string
  accept: string
  onFileSelected: (file: File) => void
  disabled?: boolean
}) {
  return (
    <label
      className={`px-3 py-2 text-xs rounded-md border border-zinc-700 text-zinc-200 hover:bg-zinc-800 cursor-pointer whitespace-nowrap ${
        disabled ? 'opacity-50 cursor-not-allowed' : ''
      }`}
    >
      {label}
      <input
        type="file"
        className="hidden"
        accept={accept}
        disabled={disabled}
        onChange={(e) => {
          const file = e.target.files?.[0]
          if (file) onFileSelected(file)
          e.currentTarget.value = ''
        }}
      />
    </label>
  )
}

function TabNavigation({ active, onChange }: { active: Tab; onChange: (t: Tab) => void }) {
  return (
    <div className="flex gap-1 mb-6 bg-zinc-900 border border-zinc-800 rounded-lg p-1 overflow-x-auto">
      {TABS.map((tab) => (
        <button
          key={tab.key}
          onClick={() => onChange(tab.key)}
          className={`flex-1 min-w-max px-4 py-2 text-sm rounded-md transition-colors ${
            active === tab.key
              ? 'bg-zinc-700 text-white font-medium'
              : 'text-zinc-400 hover:text-white hover:bg-zinc-800'
          }`}
        >
          {tab.icon} {tab.label}
        </button>
      ))}
    </div>
  )
}

// ── Tab: Identidade Visual ────────────────────────────────────

function IdentityTab({
  form,
  setForm,
  onSave,
  saving,
}: {
  form: Record<string, string>
  setForm: (fn: (prev: Record<string, string>) => Record<string, string>) => void
  onSave: () => void
  saving: boolean
}) {
  return (
    <div className="space-y-4">
      <div>
        <label htmlFor="nome-do-app" className="block text-xs text-zinc-500 mb-1">Nome do App</label>
        <input
          id="nome-do-app"
          type="text"
          value={form.app_name}
          onChange={(e) => setForm((p) => ({ ...p, app_name: e.target.value }))}
          className="w-full bg-zinc-800 border border-zinc-700 rounded-md px-3 py-2 text-sm text-white"
          placeholder="IronLog Studio"
        />
      </div>
      <div>
        <label htmlFor="nome-da-academia" className="block text-xs text-zinc-500 mb-1">Nome da Academia</label>
        <input
          id="nome-da-academia"
          type="text"
          value={form.gym_name}
          onChange={(e) => setForm((p) => ({ ...p, gym_name: e.target.value }))}
          className="w-full bg-zinc-800 border border-zinc-700 rounded-md px-3 py-2 text-sm text-white"
          placeholder="IronFit Academy"
        />
      </div>
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        <div>
          <label htmlFor="cor-primaria" className="block text-xs text-zinc-500 mb-1">Cor Primária</label>
          <div className="flex items-center gap-2">
            <input
          id="cor-primaria"
              type="color"
              value={form.primary_color_hex}
              onChange={(e) => setForm((p) => ({ ...p, primary_color_hex: e.target.value.toUpperCase() }))}
              className="w-10 h-10 rounded cursor-pointer"
            />
            <input
              type="text"
              value={form.primary_color_hex}
              onChange={(e) => setForm((p) => ({ ...p, primary_color_hex: e.target.value }))}
              className="w-full bg-zinc-800 border border-zinc-700 rounded-md px-3 py-2 text-xs font-mono text-white"
            />
          </div>
        </div>
        <div>
          <label htmlFor="cor-secundaria" className="block text-xs text-zinc-500 mb-1">Cor Secundária</label>
          <div className="flex items-center gap-2">
            <input
          id="cor-secundaria"
              type="color"
              value={form.secondary_color_hex}
              onChange={(e) => setForm((p) => ({ ...p, secondary_color_hex: e.target.value.toUpperCase() }))}
              className="w-10 h-10 rounded cursor-pointer"
            />
            <input
              type="text"
              value={form.secondary_color_hex}
              onChange={(e) => setForm((p) => ({ ...p, secondary_color_hex: e.target.value }))}
              className="w-full bg-zinc-800 border border-zinc-700 rounded-md px-3 py-2 text-xs font-mono text-white"
            />
          </div>
        </div>
      </div>
      <div>
        <label htmlFor="url-de-suporte" className="block text-xs text-zinc-500 mb-1">URL de Suporte</label>
        <input
          id="url-de-suporte"
          type="text"
          value={form.support_url}
          onChange={(e) => setForm((p) => ({ ...p, support_url: e.target.value }))}
          className="w-full bg-zinc-800 border border-zinc-700 rounded-md px-3 py-2 text-sm text-white"
          placeholder="https://wa.me/5511999999999"
        />
      </div>
      <div>
        <label htmlFor="mensagem-de-onboarding" className="block text-xs text-zinc-500 mb-1">Mensagem de Onboarding</label>
        <textarea
          id="mensagem-de-onboarding"
          value={form.onboarding_message}
          onChange={(e) => setForm((p) => ({ ...p, onboarding_message: e.target.value }))}
          rows={3}
          className="w-full bg-zinc-800 border border-zinc-700 rounded-md px-3 py-2 text-sm text-white"
          placeholder="Bem-vindo à nossa academia..."
        />
      </div>
      <button
        onClick={onSave}
        disabled={saving}
        className="px-4 py-2 btn-brand text-white rounded-md text-sm disabled:opacity-50"
      >
        {saving ? 'Salvando...' : 'Salvar Alterações'}
      </button>
    </div>
  )
}

// ── Tab: Logo do Dashboard ────────────────────────────────────

function DashboardLogoTab({
  form,
  onUpload,
  onReset,
  uploading,
}: {
  form: Record<string, string>
  onUpload: (type: 'dashboard_logo' | 'dashboard_logo_2x' | 'favicon', file: File) => void
  onReset: (type: 'dashboard_logo' | 'dashboard_logo_2x' | 'favicon') => void
  uploading: boolean
}) {
  return (
    <div className="space-y-6">
      {/* Dashboard Logo 1x */}
      <div>
        <span id="grupo-logo-do-dashboard-1x" className="block text-sm font-medium text-white mb-2">Logo do Dashboard (1x)</span>
        <div role="group" aria-labelledby="grupo-logo-do-dashboard-1x" className="flex items-center gap-4">
          <ImagePreview src={form.dashboard_logo_url || null} size={96} label="Atual" />
          <div className="flex items-center gap-2">
            <AssetUploadButton
              label={uploading ? 'Enviando...' : 'Upload 1x'}
              accept="image/png,image/jpeg,image/webp"
              disabled={uploading}
              onFileSelected={(f) => onUpload('dashboard_logo', f)}
            />
            <button
              type="button"
              onClick={() => onReset('dashboard_logo')}
              className="px-3 py-2 text-xs rounded-md border border-zinc-700 text-zinc-300 hover:bg-zinc-800"
            >
              Reset
            </button>
          </div>
        </div>
        <p className="text-xs text-zinc-500 mt-1">Min: 400×120px. PNG, JPEG ou WebP. Max 5 MB.</p>
      </div>

      {/* Dashboard Logo 2x */}
      <div>
        <span id="grupo-logo-do-dashboard-2x-retina" className="block text-sm font-medium text-white mb-2">Logo do Dashboard (2x / Retina)</span>
        <div role="group" aria-labelledby="grupo-logo-do-dashboard-2x-retina" className="flex items-center gap-4">
          <ImagePreview src={form.dashboard_logo_2x_url || null} size={96} label="Atual" />
          <div className="flex items-center gap-2">
            <AssetUploadButton
              label={uploading ? 'Enviando...' : 'Upload 2x'}
              accept="image/png,image/jpeg,image/webp"
              disabled={uploading}
              onFileSelected={(f) => onUpload('dashboard_logo_2x', f)}
            />
            <button
              type="button"
              onClick={() => onReset('dashboard_logo_2x')}
              className="px-3 py-2 text-xs rounded-md border border-zinc-700 text-zinc-300 hover:bg-zinc-800"
            >
              Reset
            </button>
          </div>
        </div>
        <p className="text-xs text-zinc-500 mt-1">Min: 800×240px. PNG, JPEG ou WebP. Max 5 MB.</p>
      </div>

      {/* Favicon */}
      <div>
        <span id="grupo-favicon" className="block text-sm font-medium text-white mb-2">Favicon</span>
        <div role="group" aria-labelledby="grupo-favicon" className="flex items-center gap-4">
          <ImagePreview src={form.favicon_url || null} size={32} label="Atual" />
          <div className="flex items-center gap-2">
            <AssetUploadButton
              label={uploading ? 'Enviando...' : 'Upload Favicon'}
              accept="image/svg+xml,image/png,image/jpeg,image/webp"
              disabled={uploading}
              onFileSelected={(f) => onUpload('favicon', f)}
            />
            <button
              type="button"
              onClick={() => onReset('favicon')}
              className="px-3 py-2 text-xs rounded-md border border-zinc-700 text-zinc-300 hover:bg-zinc-800"
            >
              Reset
            </button>
          </div>
        </div>
        <p className="text-xs text-zinc-500 mt-1">SVG recomendado. Max 512 KB. Aparece na aba do navegador.</p>
      </div>
    </div>
  )
}

// ── Tab: Ícones do App ────────────────────────────────────────

function AppIconsTab({
  form,
  onUploadLogo,
  onUploadIcons,
  onReset,
  uploading,
}: {
  form: Record<string, string>
  onUploadLogo: (file: File) => void
  onUploadIcons: (file: File) => void
  onReset: (asset: 'app_logo' | 'app_icon_1024' | 'app_icon_192' | 'app_icon_512' | 'app_adaptive_bg' | 'app_adaptive_fg') => void
  uploading: boolean
}) {
  return (
    <div className="space-y-6">
      {/* App Splash Logo */}
      <div>
        <span id="grupo-logo-do-app-splash-about" className="block text-sm font-medium text-white mb-2">Logo do App (Splash / About)</span>
        <div role="group" aria-labelledby="grupo-logo-do-app-splash-about" className="flex items-center gap-4">
          <ImagePreview src={form.app_logo_url || null} size={80} label="Atual" />
          <div className="flex items-center gap-2">
            <AssetUploadButton
              label={uploading ? 'Enviando...' : 'Upload'}
              accept="image/png,image/jpeg,image/webp"
              disabled={uploading}
              onFileSelected={(f) => onUploadLogo(f)}
            />
            <button
              type="button"
              onClick={() => onReset('app_logo')}
              className="px-3 py-2 text-xs rounded-md border border-zinc-700 text-zinc-300 hover:bg-zinc-800"
            >
              Reset
            </button>
          </div>
        </div>
        <p className="text-xs text-zinc-500 mt-1">PNG recomendado. Min: 512×512px. Max 5 MB.</p>
      </div>

      {/* App Icon 1024 with auto-resize note */}
      <div>
        <span id="grupo-app-icon-10241024-play-store-app-sto" className="block text-sm font-medium text-white mb-2">App Icon 1024×1024 (Play Store / App Store)</span>
        <div role="group" aria-labelledby="grupo-app-icon-10241024-play-store-app-sto" className="flex items-center gap-4">
          <ImagePreview src={form.app_icon_1024_url || null} size={80} label="Atual" />
          <div className="flex items-center gap-2">
            <AssetUploadButton
              label={uploading ? 'Enviando...' : 'Upload Icon 1024'}
              accept="image/png"
              disabled={uploading}
              onFileSelected={(f) => onUploadIcons(f)}
            />
            <button
              type="button"
              onClick={() => onReset('app_icon_1024')}
              className="px-3 py-2 text-xs rounded-md border border-zinc-700 text-zinc-300 hover:bg-zinc-800"
            >
              Reset
            </button>
          </div>
        </div>
        <p className="text-xs text-zinc-500 mt-1">
          Ao enviar o ícone 1024, as versões 192px e 512px são geradas automaticamente.
        </p>
      </div>

      {/* Auto-generated icons */}
      <div className="flex gap-4">
        <div>
          <ImagePreview src={form.app_icon_192_url || null} size={48} label="192px (auto)" />
          <button
            type="button"
            onClick={() => onReset('app_icon_192')}
            className="mt-2 px-3 py-2 text-xs rounded-md border border-zinc-700 text-zinc-300 hover:bg-zinc-800"
          >
            Reset 192
          </button>
        </div>
        <div>
          <ImagePreview src={form.app_icon_512_url || null} size={64} label="512px (auto)" />
          <button
            type="button"
            onClick={() => onReset('app_icon_512')}
            className="mt-2 px-3 py-2 text-xs rounded-md border border-zinc-700 text-zinc-300 hover:bg-zinc-800"
          >
            Reset 512
          </button>
        </div>
      </div>

      {/* Adaptive icons */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        <div role="group" aria-labelledby="grupo-adaptive-bg">
          <span id="grupo-adaptive-bg" className="block text-xs text-zinc-500 mb-1">
            Adaptive Icon Background
          </span>
          <ImagePreview src={form.app_adaptive_bg_url || null} size={64} />
          <button
            type="button"
            onClick={() => onReset('app_adaptive_bg')}
            className="mt-2 px-3 py-2 text-xs rounded-md border border-zinc-700 text-zinc-300 hover:bg-zinc-800"
          >
            Reset BG
          </button>
        </div>
        <div role="group" aria-labelledby="grupo-adaptive-fg">
          <span id="grupo-adaptive-fg" className="block text-xs text-zinc-500 mb-1">
            Adaptive Icon Foreground
          </span>
          <ImagePreview src={form.app_adaptive_fg_url || null} size={64} />
          <button
            type="button"
            onClick={() => onReset('app_adaptive_fg')}
            className="mt-2 px-3 py-2 text-xs rounded-md border border-zinc-700 text-zinc-300 hover:bg-zinc-800"
          >
            Reset FG
          </button>
        </div>
      </div>
      <p className="text-xs text-zinc-500">Android Adaptive Icons: min 432×432px. PNG apenas.</p>
    </div>
  )
}

// ── Tab: Preview ──────────────────────────────────────────────

function PreviewTab({ form }: { form: Record<string, string> }) {
  const primaryDark = useMemo(() => {
    const num = parseInt(form.primary_color_hex.slice(1), 16)
    const r = Math.max(0, Math.min(255, Math.round(((num >> 16) & 0xff) * 0.86)))
    const g = Math.max(0, Math.min(255, Math.round(((num >> 8) & 0xff) * 0.86)))
    const b = Math.max(0, Math.min(255, Math.round((num & 0xff) * 0.86)))
    return `#${[r, g, b].map((n) => n.toString(16).padStart(2, '0')).join('').toUpperCase()}`
  }, [form.primary_color_hex])

  return (
    <div className="space-y-6">
      {/* Dashboard header simulation */}
      <div className="bg-zinc-900 border border-zinc-800 rounded-xl p-4">
        <p className="text-xs text-zinc-500 mb-3">Simulação do Header do Dashboard</p>
        <div className="flex items-center gap-3 p-3 rounded-lg" style={{ background: form.secondary_color_hex }}>
          {form.dashboard_logo_url ? (
            <img src={form.dashboard_logo_url} alt="Logo" className="w-10 h-10 rounded object-cover" />
          ) : form.logo_url ? (
            <img src={form.logo_url} alt="Logo" className="w-10 h-10 rounded object-cover" />
          ) : (
            <div
              className="w-10 h-10 rounded flex items-center justify-center text-sm font-bold text-white"
              style={{ background: `linear-gradient(135deg, ${form.primary_color_hex}, ${primaryDark})` }}
            >
              {(form.app_name || 'IR').slice(0, 2).toUpperCase()}
            </div>
          )}
          <div>
            <div className="text-sm font-bold text-white">{form.app_name || 'IronLog'}</div>
            <div className="text-xs text-zinc-400">Dashboard de Gestão</div>
          </div>
        </div>
      </div>

      {/* CTA simulation */}
      <div className="bg-zinc-900 border border-zinc-800 rounded-xl p-4">
        <p className="text-xs text-zinc-500 mb-3">Simulação de CTA</p>
        <div
          className="rounded-lg p-4 text-sm text-white text-center font-medium"
          style={{ backgroundColor: form.primary_color_hex }}
        >
          {form.onboarding_message || 'CTA com cor primária'}
        </div>
      </div>

      {/* App splash simulation */}
      <div className="bg-zinc-900 border border-zinc-800 rounded-xl p-4">
        <p className="text-xs text-zinc-500 mb-3">Simulação de Splash do App</p>
        <div
          className="rounded-xl p-8 flex flex-col items-center justify-center gap-4 border border-white/10"
          style={{ background: `linear-gradient(160deg, ${form.secondary_color_hex}, #0B0F19)` }}
        >
          {form.app_logo_url ? (
            <img src={form.app_logo_url} alt="App Logo" className="w-24 h-24 rounded-xl object-cover" />
          ) : (
            <div
              className="w-24 h-24 rounded-xl flex items-center justify-center text-2xl font-bold text-white"
              style={{ background: `linear-gradient(135deg, ${form.primary_color_hex}, ${primaryDark})` }}
            >
              {(form.app_name || 'IR').slice(0, 2).toUpperCase()}
            </div>
          )}
          <div className="text-white font-bold">{form.app_name || 'IronLog'}</div>
        </div>
      </div>

      {/* Colors */}
      <div className="bg-zinc-900 border border-zinc-800 rounded-xl p-4">
        <p className="text-xs text-zinc-500 mb-3">Paleta de Cores</p>
        <div className="flex gap-3">
          <div className="text-center">
            <div className="w-16 h-16 rounded-lg mb-1" style={{ backgroundColor: form.primary_color_hex }} />
            <span className="text-xs text-zinc-500 font-mono">{form.primary_color_hex}</span>
          </div>
          <div className="text-center">
            <div className="w-16 h-16 rounded-lg mb-1" style={{ backgroundColor: primaryDark }} />
            <span className="text-xs text-zinc-500 font-mono">{primaryDark}</span>
          </div>
          <div className="text-center">
            <div className="w-16 h-16 rounded-lg mb-1" style={{ backgroundColor: form.secondary_color_hex }} />
            <span className="text-xs text-zinc-500 font-mono">{form.secondary_color_hex}</span>
          </div>
        </div>
      </div>
    </div>
  )
}

// ── Tab: Avançado ─────────────────────────────────────────────

function AdvancedTab({
  onReset,
  onExport,
  onImport,
  brandVersion,
}: {
  onReset: () => void
  onExport: () => void
  onImport: (file: File) => void
  brandVersion: string
}) {
  const [confirmReset, setConfirmReset] = useState(false)

  return (
    <div className="space-y-6">
      <div className="bg-zinc-900 border border-zinc-800 rounded-xl p-4">
        <h3 className="text-sm font-medium text-white mb-2">Informações</h3>
        <div className="text-xs text-zinc-400 space-y-1">
          <p>Versão atual do branding: <span className="text-white font-mono">{brandVersion}</span></p>
          <p>A versão incrementa automaticamente a cada upload ou alteração.</p>
        </div>
      </div>

      <div className="bg-zinc-900 border border-zinc-800 rounded-xl p-4">
        <h3 className="text-sm font-medium text-white mb-2">Exportar Configuração</h3>
        <p className="text-xs text-zinc-500 mb-3">Baixe um JSON com toda a configuração atual.</p>
        <button
          onClick={onExport}
          className="px-4 py-2 text-xs rounded-md border border-zinc-700 text-zinc-200 hover:bg-zinc-800"
        >
          Exportar JSON
        </button>
      </div>

      <div className="bg-zinc-900 border border-zinc-800 rounded-xl p-4">
        <h3 className="text-sm font-medium text-white mb-2">Importar Configuração</h3>
        <p className="text-xs text-zinc-500 mb-3">
          Importa apenas identidade visual (nome, cores, mensagem e suporte). Assets precisam ser enviados novamente.
        </p>
        <label className="px-4 py-2 text-xs rounded-md border border-zinc-700 text-zinc-200 hover:bg-zinc-800 cursor-pointer">
          Importar JSON
          <input
            type="file"
            className="hidden"
            accept="application/json"
            onChange={(e) => {
              const file = e.target.files?.[0]
              if (file) onImport(file)
              e.currentTarget.value = ''
            }}
          />
        </label>
      </div>

      <div className="bg-zinc-900 border border-red-900/50 rounded-xl p-4">
        <h3 className="text-sm font-medium text-red-400 mb-2">Reset para Padrão</h3>
        <p className="text-xs text-zinc-500 mb-3">
          Remove todos os assets customizados (logos, ícones, favicon) e volta ao padrão IronLog.
        </p>
        {!confirmReset ? (
          <button
            onClick={() => setConfirmReset(true)}
            className="px-4 py-2 text-xs rounded-md bg-red-900/30 text-red-300 hover:bg-red-900/50 border border-red-800"
          >
            Resetar Assets
          </button>
        ) : (
          <div className="flex items-center gap-3">
            <button
              onClick={() => {
                onReset()
                setConfirmReset(false)
              }}
              className="px-4 py-2 text-xs rounded-md bg-red-600 text-white hover:bg-red-700"
            >
              Confirmar Reset
            </button>
            <button
              onClick={() => setConfirmReset(false)}
              className="px-4 py-2 text-xs rounded-md border border-zinc-700 text-zinc-300 hover:bg-zinc-800"
            >
              Cancelar
            </button>
          </div>
        )}
      </div>
    </div>
  )
}

// ── Main Module ───────────────────────────────────────────────

export function BrandingModule() {
  const queryClient = useQueryClient()
  const [activeTab, setActiveTab] = useState<Tab>('identity')
  const [form, setForm] = useState<Record<string, string>>({
    app_name: '',
    gym_name: '',
    primary_color_hex: DEFAULTS.primary,
    secondary_color_hex: DEFAULTS.secondary,
    logo_url: '',
    dashboard_logo_url: '',
    dashboard_logo_2x_url: '',
    favicon_url: '',
    app_logo_url: '',
    app_logo_2x_url: '',
    app_icon_1024_url: '',
    app_icon_192_url: '',
    app_icon_512_url: '',
    app_adaptive_bg_url: '',
    app_adaptive_fg_url: '',
    support_url: '',
    onboarding_message: '',
  })
  const [uploadError, setUploadError] = useState<string | null>(null)

  const { data, isLoading } = useQuery({
    queryKey: ['branding-v2'],
    queryFn: async () => {
      const res = await api.get('/management/branding')
      return (res.data ?? null) as BrandingPayload | null
    },
  })

  useEffect(() => {
    if (!data) return
    setForm({
      app_name: data.app_name || '',
      gym_name: data.gym_name || '',
      primary_color_hex: normalizeHex(data.primary_color_hex, DEFAULTS.primary),
      secondary_color_hex: normalizeHex(data.secondary_color_hex, DEFAULTS.secondary),
      logo_url: data.logo_url || '',
      dashboard_logo_url: data.dashboard_logo_url || '',
      dashboard_logo_2x_url: data.dashboard_logo_2x_url || '',
      favicon_url: data.favicon_url || '',
      app_logo_url: data.app_logo_url || '',
      app_logo_2x_url: data.app_logo_2x_url || '',
      app_icon_1024_url: data.app_icon_1024_url || '',
      app_icon_192_url: data.app_icon_192_url || '',
      app_icon_512_url: data.app_icon_512_url || '',
      app_adaptive_bg_url: data.app_adaptive_bg_url || '',
      app_adaptive_fg_url: data.app_adaptive_fg_url || '',
      support_url: data.support_url || '',
      onboarding_message: data.onboarding_message || '',
    })
  }, [data])

  const saveBranding = useMutation({
    mutationFn: async () => {
      const payload = {
        app_name: form.app_name.trim() || null,
        primary_color_hex: normalizeHex(form.primary_color_hex, DEFAULTS.primary),
        secondary_color_hex: normalizeHex(form.secondary_color_hex, DEFAULTS.secondary),
        support_url: form.support_url.trim() || null,
        onboarding_message: form.onboarding_message.trim() || null,
      }
      const res = await api.patch('/management/branding', payload)
      return res.data
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['branding-v2'] })
    },
  })

  const uploadDashboardLogo = useMutation({
    mutationFn: async ({ type, file }: { type: string; file: File }) => {
      const formData = new FormData()
      const fileKey = type === 'favicon' ? 'favicon' : 'logo'
      formData.append(fileKey, file)
      if (type === 'dashboard_logo_2x') {
        formData.append('variant', '2x')
      }
      const endpoint = type === 'favicon'
        ? '/management/branding/favicon'
        : '/management/branding/dashboard-logo'
      const res = await api.post(endpoint, formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
      })
      return res.data as BrandingPayload
    },
    onSuccess: (payload) => {
      setUploadError(null)
      // Update local form state with returned URLs
      if (payload.dashboard_logo_url) {
        setForm((p) => ({ ...p, dashboard_logo_url: payload.dashboard_logo_url ?? '' }))
      }
      if (payload.dashboard_logo_2x_url) {
        setForm((p) => ({ ...p, dashboard_logo_2x_url: payload.dashboard_logo_2x_url ?? '' }))
      }
      if (payload.favicon_url) {
        setForm((p) => ({ ...p, favicon_url: payload.favicon_url ?? '' }))
      }
      queryClient.invalidateQueries({ queryKey: ['branding-v2'] })
    },
    onError: (err: unknown) => {
      const msg = err instanceof Error ? err.message : 'Falha ao enviar.'
      setUploadError(msg)
    },
  })

  // Batch upload for app icons — sends icon_1024 which auto-generates 192/512
  const uploadAppIcons = useMutation({
    mutationFn: async (file: File) => {
      const formData = new FormData()
      formData.append('icon_1024', file)
      const res = await api.post('/management/branding/app-icons', formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
      })
      return res.data as BrandingPayload
    },
    onSuccess: (payload) => {
      setUploadError(null)
      if (payload.app_icon_1024_url) {
        setForm((p) => ({ ...p, app_icon_1024_url: payload.app_icon_1024_url ?? '' }))
      }
      if (payload.app_icon_192_url) {
        setForm((p) => ({ ...p, app_icon_192_url: payload.app_icon_192_url ?? '' }))
      }
      if (payload.app_icon_512_url) {
        setForm((p) => ({ ...p, app_icon_512_url: payload.app_icon_512_url ?? '' }))
      }
      queryClient.invalidateQueries({ queryKey: ['branding-v2'] })
    },
    onError: (err: unknown) => {
      const msg = err instanceof Error ? err.message : 'Falha ao enviar ícones.'
      setUploadError(msg)
    },
  })

  const uploadAppLogo = useMutation({
    mutationFn: async (file: File) => {
      const formData = new FormData()
      formData.append('logo', file)
      const res = await api.post('/management/branding/app-logo', formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
      })
      return res.data as BrandingPayload
    },
    onSuccess: (payload) => {
      setUploadError(null)
      if (payload.app_logo_url) {
        setForm((p) => ({ ...p, app_logo_url: payload.app_logo_url ?? '' }))
      }
      if (payload.app_logo_2x_url) {
        setForm((p) => ({ ...p, app_logo_2x_url: payload.app_logo_2x_url ?? '' }))
      }
      queryClient.invalidateQueries({ queryKey: ['branding-v2'] })
    },
    onError: (err: unknown) => {
      const msg = err instanceof Error ? err.message : 'Falha ao enviar logo do app.'
      setUploadError(msg)
    },
  })

  const resetAsset = useMutation({
    mutationFn: async (asset: string) => {
      const res = await api.delete('/management/branding/reset-assets', {
        params: { asset },
      })
      return res.data
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['branding-v2'] })
    },
  })

  const resetAssets = useMutation({
    mutationFn: async () => {
      const res = await api.delete('/management/branding/reset-assets')
      return res.data
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['branding-v2'] })
    },
  })

  const importBranding = useMutation({
    mutationFn: async (payload: Record<string, string | null>) => {
      const res = await api.patch('/management/branding', payload)
      return res.data as BrandingPayload
    },
    onSuccess: (payload) => {
      setForm((prev) => ({
        ...prev,
        app_name: payload.app_name || '',
        primary_color_hex: normalizeHex(payload.primary_color_hex, DEFAULTS.primary),
        secondary_color_hex: normalizeHex(payload.secondary_color_hex, DEFAULTS.secondary),
        support_url: payload.support_url || '',
        onboarding_message: payload.onboarding_message || '',
      }))
      queryClient.invalidateQueries({ queryKey: ['branding-v2'] })
    },
  })

  const exportConfig = () => {
    const blob = new Blob([JSON.stringify(form, null, 2)], { type: 'application/json' })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = 'branding-config.json'
    a.click()
    URL.revokeObjectURL(url)
  }

  const handleImport = async (file: File) => {
    try {
      const raw = await file.text()
      const parsed = JSON.parse(raw)
      const payload = {
        app_name: parsed.app_name ? String(parsed.app_name).trim() : null,
        primary_color_hex: normalizeHex(parsed.primary_color_hex, DEFAULTS.primary),
        secondary_color_hex: normalizeHex(parsed.secondary_color_hex, DEFAULTS.secondary),
        support_url: parsed.support_url ? String(parsed.support_url).trim() : null,
        onboarding_message: parsed.onboarding_message ? String(parsed.onboarding_message).trim() : null,
      }
      importBranding.mutate(payload)
    } catch (err) {
      const msg = err instanceof Error ? err.message : 'Falha ao importar JSON.'
      setUploadError(msg)
    }
  }

  if (isLoading) {
    return (
      <div className="flex items-center justify-center h-48">
        <p className="text-zinc-500">Carregando branding...</p>
      </div>
    )
  }

  return (
    <div>
      <div className="mb-6">
        <h2 className="text-2xl font-bold">White-Label / Branding</h2>
        <p className="text-zinc-500">
          Personalize a identidade visual da academia no dashboard e no app
        </p>
      </div>

      <TabNavigation active={activeTab} onChange={setActiveTab} />

      {uploadError && (
        <div className="mb-4 p-3 rounded-lg bg-red-900/30 border border-red-800 text-red-300 text-xs">
          {uploadError}
        </div>
      )}

      <div className="grid grid-cols-1 xl:grid-cols-[1.1fr_0.9fr] gap-6">
        <div className="bg-zinc-900 border border-zinc-800 rounded-xl p-6">
          {activeTab === 'identity' && (
            <IdentityTab
              form={form}
              setForm={setForm}
              onSave={() => saveBranding.mutate()}
              saving={saveBranding.isPending}
            />
          )}
          {activeTab === 'dashboard' && (
            <DashboardLogoTab
              form={form}
              onUpload={(type, file) => uploadDashboardLogo.mutate({ type, file })}
              onReset={(type) => resetAsset.mutate(type)}
              uploading={uploadDashboardLogo.isPending}
            />
          )}
          {activeTab === 'app' && (
            <AppIconsTab
              form={form}
              onUploadLogo={(file) => uploadAppLogo.mutate(file)}
              onUploadIcons={(file) => uploadAppIcons.mutate(file)}
              onReset={(asset) => resetAsset.mutate(asset)}
              uploading={uploadAppIcons.isPending || uploadAppLogo.isPending || uploadDashboardLogo.isPending}
            />
          )}
          {activeTab === 'preview' && <PreviewTab form={form} />}
          {activeTab === 'advanced' && (
            <AdvancedTab
              brandVersion={data?.brand_version || 'v1'}
              onReset={() => resetAssets.mutate()}
              onExport={exportConfig}
              onImport={handleImport}
            />
          )}
        </div>

        {/* Right column: always shows preview context */}
        <div className="space-y-4">
          <PreviewTab form={form} />
        </div>
      </div>
    </div>
  )
}
