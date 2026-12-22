const TOKEN_KEY = 'flowfair.token'
const USER_KEY = 'flowfair.user'

export function getToken() {
  return localStorage.getItem(TOKEN_KEY) || ''
}

export function getUser() {
  const raw = localStorage.getItem(USER_KEY)
  return raw ? JSON.parse(raw) : null
}

export function setSession(token, user) {
  localStorage.setItem(TOKEN_KEY, token)
  localStorage.setItem(USER_KEY, JSON.stringify(user))
}

export function clearSession() {
  localStorage.removeItem(TOKEN_KEY)
  localStorage.removeItem(USER_KEY)
}

export class ApiError extends Error {
  constructor(message, code, status) {
    super(message)
    this.code = code
    this.status = status
  }
}

export async function api(path, { method = 'GET', body, auth = true } = {}) {
  const headers = { 'Content-Type': 'application/json' }
  if (auth) {
    const token = getToken()
    if (token) headers.Authorization = `Bearer ${token}`
  }
  const res = await fetch(`/api${path}`, {
    method,
    headers,
    body: body === undefined ? undefined : JSON.stringify(body),
  })
  let payload = null
  const text = await res.text()
  if (text) {
    try {
      payload = JSON.parse(text)
    } catch {
      payload = { detail: text }
    }
  }
  if (!res.ok) {
    const detail = payload && payload.detail
    const message = typeof detail === 'string' ? detail : detail?.message || 'Something went wrong'
    const code = typeof detail === 'object' ? detail?.code : undefined
    throw new ApiError(message, code, res.status)
  }
  return payload
}

export function rupees(paise) {
  if (paise === null || paise === undefined) return '-'
  return `Rs ${(paise / 100).toFixed(2)}`
}

export function litres(value) {
  if (value === null || value === undefined) return '-'
  return Number(value).toFixed(2)
}

export function shortTime(iso) {
  if (!iso) return '-'
  const date = new Date(iso)
  return date.toLocaleTimeString('en-IN', { hour: '2-digit', minute: '2-digit', second: '2-digit' })
}
