// Klient REST z obsługą tokenu JWT.

const TOKEN_KEY = 'ducky_token'

export const getToken = () => {
  try { return localStorage.getItem(TOKEN_KEY) } catch { return null }
}
export const setToken = (t) => {
  try { t ? localStorage.setItem(TOKEN_KEY, t) : localStorage.removeItem(TOKEN_KEY) } catch { /* brak dostępu */ }
}

async function request(path, options = {}) {
  const headers = { ...(options.headers || {}) }
  const token = getToken()
  if (token) headers.Authorization = `Bearer ${token}`
  const res = await fetch(path, { ...options, headers })
  if (!res.ok) {
    const body = await res.json().catch(() => ({}))
    throw new Error(typeof body.detail === 'string' ? body.detail : `Błąd serwera (${res.status})`)
  }
  return res.status === 204 ? null : res.json()
}

export const api = {
  market: () => request('/api/market'),
  candles: (symbol, interval = '1h') => request(`/api/coins/${symbol}/candles?interval=${interval}&limit=500`),
  news: (symbol, limit = 30) => request(`/api/news?limit=${limit}${symbol ? `&symbol=${symbol}` : ''}`),
  me: () => request('/api/auth/me'),
  register: (email, password) =>
    request('/api/auth/register', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ email, password }),
    }),
  login: async (email, password) => {
    const body = new URLSearchParams({ username: email, password })
    const data = await request('/api/auth/login', { method: 'POST', body })
    setToken(data.access_token)
    return data
  },
  watchlist: () => request('/api/watchlist'),
  watch: (symbol) => request(`/api/watchlist/${symbol}`, { method: 'PUT' }),
  unwatch: (symbol) => request(`/api/watchlist/${symbol}`, { method: 'DELETE' }),
}
