/** Axios HTTP client with auth + tenant interceptors. */
import axios from 'axios'

const csrfCookieName = import.meta.env.VITE_CSRF_COOKIE_NAME ?? 'ironlog_csrf_token'
const csrfHeaderName = import.meta.env.VITE_CSRF_HEADER_NAME ?? 'X-CSRF-Token'

function getCookie(name: string): string | null {
  const escapedName = name.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')
  const match = document.cookie.match(new RegExp(`(?:^|; )${escapedName}=([^;]*)`))
  return match ? decodeURIComponent(match[1]) : null
}

function setRequestHeader(
  config: { headers?: Record<string, unknown> & { set?: (name: string, value: string) => void } },
  name: string,
  value: string,
): void {
  if (!config.headers) {
    config.headers = { [name]: value }
    return
  }

  if (typeof config.headers.set === 'function') {
    config.headers.set(name, value)
    return
  }

  config.headers[name] = value
}

export const api = axios.create({
  baseURL: '/api/v1',
  withCredentials: true, // Send cookies automatically
  headers: {
    'Content-Type': 'application/json',
  },
})

// ── Request interceptor: inject tenant header ──
api.interceptors.request.use((config) => {
  // Keep tenant context on every request when a gym is selected.
  const gymId = localStorage.getItem('currentGymId')
  if (gymId) {
    setRequestHeader(config, 'X-Gym-Id', gymId)
  }

  const method = (config.method ?? 'get').toUpperCase()
  const needsCsrf = ['POST', 'PUT', 'PATCH', 'DELETE'].includes(method)
  if (needsCsrf) {
    const csrfToken = getCookie(csrfCookieName)
    if (csrfToken) {
      setRequestHeader(config, csrfHeaderName, csrfToken)
    }
  }
  return config
})

// ── Response interceptor: handle 401 ──
api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      // Avoid redirect/reload loop when already on login route.
      if (window.location.pathname !== '/login') {
        window.location.assign('/login')
      }
    }
    return Promise.reject(error)
  },
)
