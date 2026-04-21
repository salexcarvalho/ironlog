/** Login form module. */
import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { useAuthStore } from '../../shared/hooks/useAuthStore'
import { resolveBrandingTheme } from '../../shared/theme/branding'
import { BRANDING_CACHE_KEY } from '../../shared/hooks/useBrandingTheme'

export function AuthModule() {
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)
  const { login } = useAuthStore()
  const navigate = useNavigate()
  const cachedBranding = (() => {
    try {
      const raw = localStorage.getItem(BRANDING_CACHE_KEY)
      return raw ? resolveBrandingTheme(JSON.parse(raw)) : resolveBrandingTheme()
    } catch {
      return resolveBrandingTheme()
    }
  })()

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setError('')
    setLoading(true)
    try {
      await login(email, password)
      navigate('/overview', { replace: true })
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : 'Login failed'
      setError(msg)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="min-h-screen bg-zinc-950 flex items-center justify-center px-4">
      <div className="w-full max-w-md p-8 bg-zinc-900/95 border border-zinc-800 rounded-xl card-elevated">
        <div className="text-center mb-8">
          <div className="flex justify-center mb-3">
            {cachedBranding.logoUrl ? (
              <img
                src={cachedBranding.logoUrl}
                alt={`${cachedBranding.appName} logo`}
                className="w-14 h-14 rounded-xl object-cover bg-zinc-800"
              />
            ) : (
              <div className="w-14 h-14 rounded-xl brand-strip flex items-center justify-center text-sm font-bold">
                {cachedBranding.appName.slice(0, 2).toUpperCase()}
              </div>
            )}
          </div>
          <h1 className="text-2xl font-bold text-orange">{cachedBranding.appName}</h1>
          <p className="text-zinc-500 mt-1">Dashboard — Login</p>
        </div>

        <form onSubmit={handleSubmit} className="space-y-4">
          {error && (
            <div className="bg-red-900/30 border border-red-800 text-red-300 rounded-md px-4 py-2 text-sm">
              {error}
            </div>
          )}

          <div>
            <label htmlFor="email" className="block text-sm text-zinc-400 mb-1">
              Email
            </label>
            <input
              id="email"
              type="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              className="w-full bg-zinc-800 border border-zinc-700 rounded-md px-3 py-2 text-white focus:outline-none focus:ring-1 focus:ring-orange"
              required
              autoComplete="email"
            />
          </div>

          <div>
            <label htmlFor="password" className="block text-sm text-zinc-400 mb-1">
              Password
            </label>
            <input
              id="password"
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              className="w-full bg-zinc-800 border border-zinc-700 rounded-md px-3 py-2 text-white focus:outline-none focus:ring-1 focus:ring-orange"
              required
              autoComplete="current-password"
            />
          </div>

          <button
            type="submit"
            disabled={loading}
            className="w-full btn-brand disabled:opacity-50 text-white font-semibold py-2 rounded-md transition-colors"
          >
            {loading ? 'Entrando...' : 'Entrar'}
          </button>
        </form>
      </div>
    </div>
  )
}
