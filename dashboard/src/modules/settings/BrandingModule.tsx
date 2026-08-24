/**
 * BrandingModule — Visual da Academia (White-label)
 * Permite ao gestor configurar cores, logo e textos da academia.
 */
import { useEffect, useId, useRef, useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { api } from '../../infra/api'
import { useTenantStore } from '../../shared/hooks/useTenantStore'
import {
  SectionHeader, Button, AlertBanner, LoadingSpinner,
} from '../../shared/ui/components'

// ── Types ─────────────────────────────────────────────────────────────────────

interface Branding {
  gym_name: string
  app_name: string
  primary_color_hex: string
  secondary_color_hex: string
  logo_url: string | null
  support_url: string | null
  onboarding_message: string | null
}

type BrandingDraft = {
  app_name: string
  primary_color_hex: string
  secondary_color_hex: string
  support_url: string
  onboarding_message: string
}

const DEFAULTS: BrandingDraft = {
  app_name: '',
  primary_color_hex: '#FF6B35',
  secondary_color_hex: '#0B1220',
  support_url: '',
  onboarding_message: '',
}

// ── Helpers ───────────────────────────────────────────────────────────────────

function isValidHex(value: string): boolean {
  return /^#([0-9A-Fa-f]{6})$/.test(value)
}

// ── Sub-components ────────────────────────────────────────────────────────────

function ColorField({
  label,
  value,
  onChange,
}: {
  label: string
  value: string
  onChange: (v: string) => void
}) {
  const valid = isValidHex(value)
  // Dois controles sob um rótulo: ele aponta para o campo de texto, que é o
  // primário, e o seletor de cor ganha nome próprio. `useId` garante unicidade
  // quando o componente aparece mais de uma vez na mesma tela.
  const fieldId = useId()
  return (
    <div>
      <label
        htmlFor={fieldId}
        className="text-xs text-zinc-500 uppercase tracking-wider font-semibold mb-1.5 block"
      >
        {label}
      </label>
      <div className="flex items-center gap-3">
        <input
          type="color"
          aria-label={`${label} — seletor de cor`}
          value={valid ? value : '#000000'}
          onChange={(e) => onChange(e.target.value.toUpperCase())}
          className="w-10 h-10 rounded-lg border border-zinc-700 cursor-pointer bg-zinc-900 p-0.5"
          style={{ colorScheme: 'dark' }}
        />
        <input
          id={fieldId}
          type="text"
          value={value}
          maxLength={7}
          onChange={(e) => onChange(e.target.value.toUpperCase())}
          placeholder="#FF6B35"
          className={`flex-1 bg-zinc-900 border rounded-xl px-4 py-2.5 text-sm font-mono text-white
            focus:outline-none focus:ring-2 focus:ring-orange/50 transition
            ${valid ? 'border-zinc-700' : 'border-red-700'}`}
        />
        <div
          className="w-10 h-10 rounded-lg border border-zinc-700 flex-shrink-0"
          style={{ backgroundColor: valid ? value : 'transparent' }}
        />
      </div>
      {!valid && (
        <p className="text-xs text-red-400 mt-1">Formato inválido — use #RRGGBB</p>
      )}
    </div>
  )
}

function PhoneMockup({
  draft,
  logoPreview,
  serverLogoUrl,
  gymName,
}: {
  draft: BrandingDraft
  logoPreview: string | null
  serverLogoUrl: string | null
  gymName: string
}) {
  const bg = draft.secondary_color_hex || '#0B1220'
  const accent = draft.primary_color_hex || '#FF6B35'
  const displayLogo = logoPreview ?? serverLogoUrl

  return (
    <div className="flex flex-col items-center">
      <p className="text-xs text-zinc-600 uppercase tracking-wider font-semibold mb-3">
        Preview no App
      </p>
      <div
        className="relative w-40 rounded-3xl border-2 border-zinc-700 shadow-2xl overflow-hidden"
        style={{ aspectRatio: '9 / 19', backgroundColor: bg }}
      >
        {/* Status bar */}
        <div className="flex justify-between px-4 pt-3 pb-1">
          <span className="text-white/40 text-[8px]">9:41</span>
          <span className="text-white/40 text-[8px]">■■■</span>
        </div>

        {/* Logo + name */}
        <div className="flex flex-col items-center py-4 px-3">
          {displayLogo ? (
            <img
              src={displayLogo}
              alt="Logo"
              className="w-14 h-14 rounded-2xl object-contain mb-2"
              style={{ background: 'rgba(255,255,255,0.06)' }}
            />
          ) : (
            <div
              className="w-14 h-14 rounded-2xl mb-2 flex items-center justify-center text-2xl"
              style={{ backgroundColor: accent + '22' }}
            >
              🏋️
            </div>
          )}
          <p className="text-white text-[10px] font-bold text-center leading-tight">
            {draft.app_name || gymName || 'Minha Academia'}
          </p>
        </div>

        {/* Mock CTA */}
        <div className="px-3 mt-1">
          <div
            className="w-full py-2.5 rounded-xl text-[9px] font-semibold text-center text-white"
            style={{ backgroundColor: accent }}
          >
            Iniciar Treino
          </div>
        </div>

        {/* Mock nav */}
        <div
          className="absolute bottom-0 left-0 right-0 h-8 flex items-center justify-around px-2"
          style={{ backgroundColor: bg, borderTop: `1px solid ${accent}33` }}
        >
          {['🏠', '📊', '👥', '⚙️'].map((icon) => (
            <span key={icon} className="text-[10px] opacity-70">{icon}</span>
          ))}
        </div>
      </div>
    </div>
  )
}

// ── Main Module ───────────────────────────────────────────────────────────────

export function BrandingModule() {
  const { currentGymId } = useTenantStore()
  const queryClient = useQueryClient()
  const logoInputRef = useRef<HTMLInputElement>(null)
  const [successMsg, setSuccessMsg] = useState<string | null>(null)

  const [draft, setDraft] = useState<BrandingDraft>(DEFAULTS)
  const [logoPreview, setLogoPreview] = useState<string | null>(null)
  const [logoFile, setLogoFile] = useState<File | null>(null)

  const { data: branding, isLoading } = useQuery({
    queryKey: ['whitelabel', currentGymId],
    queryFn: async () => {
      const res = await api.get('/management/whitelabel')
      return (res.data.data ?? res.data) as Branding | null
    },
    enabled: !!currentGymId,
  })

  // Sync local draft when server data arrives
  useEffect(() => {
    if (branding) {
      setDraft({
        app_name: branding.app_name ?? '',
        primary_color_hex: branding.primary_color_hex ?? '#FF6B35',
        secondary_color_hex: branding.secondary_color_hex ?? '#0B1220',
        support_url: branding.support_url ?? '',
        onboarding_message: branding.onboarding_message ?? '',
      })
    }
  }, [branding])

  const saveSettings = useMutation({
    mutationFn: async () => {
      const res = await api.patch('/management/whitelabel', {
        app_name: draft.app_name || undefined,
        primary_color_hex: draft.primary_color_hex || undefined,
        secondary_color_hex: draft.secondary_color_hex || undefined,
        support_url: draft.support_url || undefined,
        onboarding_message: draft.onboarding_message || undefined,
      })
      return res.data.data ?? res.data
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['whitelabel'] })
      setSuccessMsg('Configurações salvas com sucesso!')
      setTimeout(() => setSuccessMsg(null), 4000)
    },
  })

  const uploadLogo = useMutation({
    mutationFn: async (file: File) => {
      const form = new FormData()
      form.append('logo', file)
      const res = await api.post('/management/whitelabel/logo', form, {
        headers: { 'Content-Type': 'multipart/form-data' },
      })
      return (res.data.data ?? res.data) as Branding
    },
    onSuccess: (data: Branding) => {
      queryClient.invalidateQueries({ queryKey: ['whitelabel'] })
      setLogoPreview(data.logo_url)
      setLogoFile(null)
      setSuccessMsg('Logo carregada com sucesso!')
      setTimeout(() => setSuccessMsg(null), 4000)
    },
  })

  const handleLogoChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0]
    if (!file) return
    setLogoFile(file)
    setLogoPreview(URL.createObjectURL(file))
  }

  const handleSaveAll = async () => {
    if (logoFile) await uploadLogo.mutateAsync(logoFile)
    await saveSettings.mutateAsync()
  }

  const isSaving = saveSettings.isPending || uploadLogo.isPending

  if (!currentGymId) {
    return (
      <AlertBanner variant="info">
        Selecione uma academia no menu lateral para configurar o visual.
      </AlertBanner>
    )
  }

  if (isLoading) return <LoadingSpinner message="Carregando configurações de branding..." />

  return (
    <div>
      <SectionHeader
        title="Visual da Academia"
        subtitle="Personalize cores, logo e nome do app para o white-label"
        actions={
          <Button variant="primary" loading={isSaving} onClick={handleSaveAll}>
            💾 Salvar alterações
          </Button>
        }
      />

      {successMsg && (
        <div className="mb-6">
          <AlertBanner variant="success">{successMsg}</AlertBanner>
        </div>
      )}

      <div className="grid grid-cols-1 xl:grid-cols-3 gap-6">

        {/* ── Form (2 cols) ─────────────────────────────────────────── */}
        <div className="xl:col-span-2 space-y-6">

          {/* Logo */}
          <div className="card-elevated border border-zinc-800 rounded-2xl p-6">
            <p className="text-xs text-zinc-500 uppercase tracking-wider font-semibold mb-4">Logo</p>
            <div className="flex items-center gap-4">
              <div className="w-20 h-20 rounded-2xl border border-zinc-700 overflow-hidden bg-zinc-900
                flex items-center justify-center flex-shrink-0">
                {(logoPreview ?? branding?.logo_url) ? (
                  <img
                    src={logoPreview ?? branding?.logo_url ?? ''}
                    alt="Logo"
                    className="w-full h-full object-contain p-1"
                  />
                ) : (
                  <span className="text-3xl">🏋️</span>
                )}
              </div>
              <div>
                <input
                  ref={logoInputRef}
                  type="file"
                  accept="image/jpeg,image/png,image/webp"
                  className="hidden"
                  onChange={handleLogoChange}
                />
                <Button variant="secondary" size="sm" onClick={() => logoInputRef.current?.click()}>
                  📁 Escolher logo
                </Button>
                <p className="text-xs text-zinc-600 mt-1.5">
                  JPEG, PNG ou WebP · Máx. 5 MB · Recomendado: 256×256
                </p>
                {logoFile && (
                  <p className="text-xs text-orange mt-1">✓ {logoFile.name} pronto para envio</p>
                )}
              </div>
            </div>
          </div>

          {/* Identidade */}
          <div className="card-elevated border border-zinc-800 rounded-2xl p-6 space-y-4">
            <p className="text-xs text-zinc-500 uppercase tracking-wider font-semibold">Identidade</p>

            <div>
              <label htmlFor="nome-do-app-exibido-no-mobile" className="text-xs text-zinc-500 uppercase tracking-wider font-semibold mb-1.5 block">
                Nome do App (exibido no mobile)
              </label>
              <input
          id="nome-do-app-exibido-no-mobile"
                type="text"
                value={draft.app_name}
                onChange={(e) => setDraft((d) => ({ ...d, app_name: e.target.value }))}
                placeholder="Ex: Iron Gym"
                className="w-full bg-zinc-900 border border-zinc-700 rounded-xl px-4 py-2.5 text-sm text-white
                  focus:outline-none focus:ring-2 focus:ring-orange/50 transition"
              />
            </div>

            <div>
              <label htmlFor="mensagem-de-onboarding" className="text-xs text-zinc-500 uppercase tracking-wider font-semibold mb-1.5 block">
                Mensagem de Onboarding
              </label>
              <textarea
          id="mensagem-de-onboarding"
                rows={3}
                value={draft.onboarding_message}
                onChange={(e) => setDraft((d) => ({ ...d, onboarding_message: e.target.value }))}
                placeholder="Bem-vindo ao seu espaço de evolução! 💪"
                className="w-full bg-zinc-900 border border-zinc-700 rounded-xl px-4 py-2.5 text-sm text-white
                  focus:outline-none focus:ring-2 focus:ring-orange/50 transition resize-none"
              />
            </div>

            <div>
              <label htmlFor="url-de-suporte" className="text-xs text-zinc-500 uppercase tracking-wider font-semibold mb-1.5 block">
                URL de Suporte
              </label>
              <input
          id="url-de-suporte"
                type="url"
                value={draft.support_url}
                onChange={(e) => setDraft((d) => ({ ...d, support_url: e.target.value }))}
                placeholder="https://wa.me/55119..."
                className="w-full bg-zinc-900 border border-zinc-700 rounded-xl px-4 py-2.5 text-sm text-white
                  focus:outline-none focus:ring-2 focus:ring-orange/50 transition font-mono"
              />
            </div>
          </div>

          {/* Cores */}
          <div className="card-elevated border border-zinc-800 rounded-2xl p-6 space-y-4">
            <p className="text-xs text-zinc-500 uppercase tracking-wider font-semibold">Paleta de Cores</p>
            <ColorField
              label="Cor Primária (botões, destaques)"
              value={draft.primary_color_hex}
              onChange={(v) => setDraft((d) => ({ ...d, primary_color_hex: v }))}
            />
            <ColorField
              label="Cor Secundária (fundo, barra de nav)"
              value={draft.secondary_color_hex}
              onChange={(v) => setDraft((d) => ({ ...d, secondary_color_hex: v }))}
            />
          </div>
        </div>

        {/* ── Preview mockup (1 col) ────────────────────────────────── */}
        <div className="flex items-start justify-center pt-4 xl:pt-0">
          <PhoneMockup
            draft={draft}
            logoPreview={logoPreview}
            serverLogoUrl={branding?.logo_url ?? null}
            gymName={branding?.gym_name ?? ''}
          />
        </div>
      </div>
    </div>
  )
}
