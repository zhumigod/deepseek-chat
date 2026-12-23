const TOKEN_KEY = 'ds_token'
const USER_KEY = 'ds_username'

export const getToken = () => localStorage.getItem(TOKEN_KEY)
export const getUsername = () => localStorage.getItem(USER_KEY)
export function setAuth(token, username) {
  localStorage.setItem(TOKEN_KEY, token)
  localStorage.setItem(USER_KEY, username)
}
export function clearAuth() {
  localStorage.removeItem(TOKEN_KEY)
  localStorage.removeItem(USER_KEY)
}

export class ApiError extends Error {
  constructor(message, status) {
    super(message)
    this.status = status
  }
}

const FIELD_LABELS = { username: '用户名', password: '密码', api_key: 'API Key', title: '会话标题' }

/** FastAPI 422 的 detail 是数组，转成可读中文提示 */
function formatDetail(detail, status, fallback) {
  if (typeof detail === 'string') return detail
  if (Array.isArray(detail)) {
    return detail.map((item) => {
      const key = item.loc && item.loc.length ? item.loc[item.loc.length - 1] : ''
      const field = FIELD_LABELS[key] || key || '输入内容'
      const type = item.type || ''
      if (type.includes('too_short')) return `${field}至少需要 ${item.ctx && item.ctx.min_length} 位`
      if (type.includes('too_long')) return `${field}最多 ${item.ctx && item.ctx.max_length} 位`
      if (type.includes('missing')) return `请填写${field}`
      return item.msg || '输入格式不正确'
    }).join('；')
  }
  return detail ? String(detail) : `${fallback} (${status})`
}

export async function request(path, { method = 'GET', body } = {}) {
  const headers = { 'Content-Type': 'application/json' }
  const token = getToken()
  if (token) headers.Authorization = 'Bearer ' + token
  const resp = await fetch(path, { method, headers, body: body ? JSON.stringify(body) : undefined })
  if (resp.status === 401) {
    clearAuth()
    window.location.href = '/login'
    throw new ApiError('登录已过期', 401)
  }
  const data = await resp.json().catch(() => ({}))
  if (!resp.ok) throw new ApiError(formatDetail(data.detail, resp.status, '请求失败'), resp.status)
  return data
}

export const api = {
  register: (username, password) => request('/api/auth/register', { method: 'POST', body: { username, password } }),
  login: (username, password) => request('/api/auth/login', { method: 'POST', body: { username, password } }),
  me: () => request('/api/auth/me'),
  setApiKey: (api_key) => request('/api/user/api-key', { method: 'PUT', body: { api_key } }),
  balance: () => request('/api/user/balance'),
  listConversations: () => request('/api/conversations'),
  createConversation: (title) => request('/api/conversations', { method: 'POST', body: { title } }),
  renameConversation: (id, title) => request('/api/conversations/' + id, { method: 'PATCH', body: { title } }),
  deleteConversation: (id) => request('/api/conversations/' + id, { method: 'DELETE' }),
  listMessages: (id) => request('/api/conversations/' + id + '/messages'),
}

/**
 * SSE 流式对话（POST + fetch ReadableStream）。
 * onEvent 依次收到: start / search / reasoning / content / title / done / error
 */
export async function streamChat(convId, payload, onEvent, signal) {
  const resp = await fetch('/api/conversations/' + convId + '/chat', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', Authorization: 'Bearer ' + getToken() },
    body: JSON.stringify(payload),
    signal,
  })
  if (!resp.ok) {
    const data = await resp.json().catch(() => ({}))
    throw new ApiError(formatDetail(data.detail, resp.status, '对话请求失败'), resp.status)
  }
  const reader = resp.body.getReader()
  const decoder = new TextDecoder('utf-8')
  let buffer = ''
  for (;;) {
    const { done, value } = await reader.read()
    if (done) break
    buffer += decoder.decode(value, { stream: true })
    let idx
    while ((idx = buffer.indexOf('\n\n')) >= 0) {
      const raw = buffer.slice(0, idx)
      buffer = buffer.slice(idx + 2)
      for (const line of raw.split('\n')) {
        if (line.startsWith('data:')) {
          try {
            onEvent(JSON.parse(line.slice(5).trim()))
          } catch {
            /* 忽略坏帧 */
          }
        }
      }
    }
  }
}
