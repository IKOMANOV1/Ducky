// Klient REST z obsługą tokenu JWT.

const TOKEN_KEY = 'ducky_token'

export const getToken = () => {
  try { return localStorage.getItem(TOKEN_KEY) } catch { return null }
}
export const setToken = (t) => {
  try { t ? localStorage.setItem(TOKEN_KEY, t) : localStorage.removeItem(TOKEN_KEY) } catch { /* brak dostępu */ }
}

const json = (method, body) => ({ method, headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) })

async function request(path, options = {}) {
  const headers = { ...(options.headers || {}) }
  const token = getToken()
  if (token) headers.Authorization = `Bearer ${token}`
  const res = await fetch(path, { ...options, headers })
  if (!res.ok) {
    const body = await res.json().catch(() => ({}))
    if (Array.isArray(body.detail)) throw new Error('Sprawdź poprawność wpisanych danych')
    throw new Error(typeof body.detail === 'string' ? body.detail : `Błąd serwera (${res.status})`)
  }
  return res.status === 204 ? null : res.json()
}

export const api = {
  market: () => request('/api/market'),
  candles: (symbol, interval = '1h', limit = 500) => request(`/api/coins/${symbol}/candles?interval=${interval}&limit=${limit}`),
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
  moves: (symbol) => request(`/api/coins/${symbol}/moves?hours=500`),
  coinMemory: (symbol) => request(`/api/coins/${symbol}/memory`),
  compare: (symbols, interval, limit) => request(`/api/compare?symbols=${symbols.join(',')}&interval=${interval}&limit=${limit}`),
  memory: () => request('/api/analytics/memory'),
  sources: () => request('/api/analytics/sources'),
  strategies: () => request('/api/backtest/strategies'),
  backtest: (body) => request('/api/backtest', json('POST', body)),
  report: (newsId, reason, comment) => request(`/api/news/${newsId}/report`, json('POST', { reason, comment })),
  alertKinds: () => request('/api/alerts/kinds'),
  alerts: () => request('/api/alerts'),
  createAlert: (body) => request('/api/alerts', json('POST', body)),
  toggleAlert: (id, active) => request(`/api/alerts/${id}`, json('PATCH', { active })),
  deleteAlert: (id) => request(`/api/alerts/${id}`, { method: 'DELETE' }),
  notifications: () => request('/api/notifications'),
  readAll: () => request('/api/notifications/read-all', { method: 'POST' }),
  admin: {
    reports: () => request('/api/admin/reports'),
    resolve: (id, action, coins = []) => request(`/api/admin/reports/${id}/resolve`, json('POST', { action, coins })),
    users: () => request('/api/users'),
    setRole: (id, role) => request(`/api/users/${id}/role`, json('PATCH', { role })),
    block: (id, hours) => request(`/api/users/${id}/block`, json('POST', { hours })),
    sources: () => request('/api/admin/sources'),
    addSource: (name, url) => request('/api/admin/sources', json('POST', { name, url })),
    toggleSource: (id, enabled) => request(`/api/admin/sources/${id}`, json('PATCH', { enabled })),
    settings: () => request('/api/admin/settings'),
    setSetting: (key, value) => request(`/api/admin/settings/${key}`, json('PUT', { value })),
    audit: () => request('/api/users/audit'),
  },
  watchlist: () => request('/api/watchlist'),
  watch: (symbol) => request(`/api/watchlist/${symbol}`, { method: 'PUT' }),
  unwatch: (symbol) => request(`/api/watchlist/${symbol}`, { method: 'DELETE' }),
}
