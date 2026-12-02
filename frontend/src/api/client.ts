import axios, { AxiosError, type InternalAxiosRequestConfig } from 'axios'
import { useAuth } from '../store/auth'
import { useCartToken } from '../store/cartToken'
import { useLanguage } from '../store/language'

export const api = axios.create({ baseURL: '/api/v1' })

api.interceptors.request.use((config) => {
  const { access } = useAuth.getState()
  if (access) config.headers.Authorization = `Bearer ${access}`
  config.headers['X-Cart-Token'] = useCartToken.getState().token
  config.headers['Accept-Language'] = useLanguage.getState().language
  return config
})

let refreshing: Promise<string | null> | null = null

async function refreshAccess(): Promise<string | null> {
  const { refresh, setAccess, logout } = useAuth.getState()
  if (!refresh) return null
  try {
    const { data } = await axios.post('/api/v1/auth/refresh/', { refresh })
    setAccess(data.access)
    return data.access as string
  } catch {
    logout()
    return null
  }
}

api.interceptors.response.use(
  (r) => r,
  async (error: AxiosError) => {
    const original = error.config as (InternalAxiosRequestConfig & { _retry?: boolean }) | undefined
    if (error.response?.status === 401 && original && !original._retry && useAuth.getState().refresh) {
      original._retry = true
      refreshing ??= refreshAccess().finally(() => (refreshing = null))
      const token = await refreshing
      if (token) {
        original.headers.Authorization = `Bearer ${token}`
        return api(original)
      }
    }
    return Promise.reject(error)
  },
)

/** Extract a human readable message from a DRF error response. */
export function errorMessage(e: unknown, fallback = 'Error'): string {
  const err = e as AxiosError<Record<string, unknown>>
  const d = err.response?.data
  if (!d) return fallback
  if (typeof d === 'string') return fallback
  if (typeof d.detail === 'string') return d.detail
  const first = Object.values(d)[0]
  if (Array.isArray(first)) return String(first[0])
  if (typeof first === 'string') return first
  return fallback
}
