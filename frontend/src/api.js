const FIELD_NAMES = {
  title: '曲名',
  artist: '艺人',
  key: '调性',
  play: '演奏调',
  capo: '变调夹',
  tuning: '调弦',
  content: '谱面文本',
  document: '结构化曲谱',
  tags: '标签',
  file: '文件',
  credit: '署名',
}

function translateValidationMsg(msg) {
  const text = String(msg || '')
  const rules = [
    [/^(Value error,\s*)?Field required$/i, '为必填项'],
    [/String should have at least 1 character/i, '不能为空'],
    [/Input should be a valid integer/i, '必须是整数'],
    [/Input should be less than or equal to 12/i, '不能大于 12'],
    [/Input should be greater than or equal to 0/i, '不能小于 0'],
    [/either content or document is required/i, '需要提供谱面文本或结构化曲谱'],
  ]
  for (const [pattern, label] of rules) {
    if (pattern.test(text)) return label
  }
  return text
}

function formatDetail(detail) {
  if (typeof detail === 'string') return detail
  if (Array.isArray(detail)) {
    return detail
      .map((item) => {
        const loc = Array.isArray(item.loc) ? item.loc[item.loc.length - 1] : ''
        const field = FIELD_NAMES[loc] || loc
        const msg = translateValidationMsg(item.msg)
        return field ? `${field}${msg.startsWith('为') || msg.startsWith('不能') || msg.startsWith('必须') ? msg : `：${msg}`}` : msg
      })
      .filter(Boolean)
      .join('；')
  }
  if (detail && typeof detail === 'object') return JSON.stringify(detail)
  return ''
}

async function parseError(res) {
  try {
    const body = await res.json()
    const message = formatDetail(body.detail)
    if (message) return message
    return '请求未能完成。'
  } catch {
    if (res.status === 404) return '找不到这条记录。'
    if (res.status === 422) return '填写的内容不符合要求。'
    return res.statusText || '请求未能完成。'
  }
}

async function request(path, options = {}) {
  const { body, headers, ...rest } = options
  const res = await fetch(path, {
    headers: body ? { 'Content-Type': 'application/json', ...headers } : headers,
    body: body !== undefined ? JSON.stringify(body) : undefined,
    ...rest,
  })
  if (!res.ok) {
    throw new Error(await parseError(res))
  }
  if (res.status === 204) return null
  return res.json()
}

export const api = {
  listTabs(q) {
    const suffix = q ? `?q=${encodeURIComponent(q)}` : ''
    return request(`/api/tabs${suffix}`)
  },
  getTab(id) {
    return request(`/api/tabs/${id}`)
  },
  createTab(payload) {
    return request('/api/tabs', { method: 'POST', body: payload })
  },
  updateTab(id, payload) {
    return request(`/api/tabs/${id}`, { method: 'PUT', body: payload })
  },
  deleteTab(id) {
    return request(`/api/tabs/${id}`, { method: 'DELETE' })
  },
  listNotes(id) {
    return request(`/api/tabs/${id}/notes`)
  },
  addNote(id, content) {
    return request(`/api/tabs/${id}/notes`, { method: 'POST', body: { content } })
  },
  deleteNote(id) {
    return request(`/api/notes/${id}`, { method: 'DELETE' })
  },
  parseTab(payload) {
    return request('/api/parse', { method: 'POST', body: payload })
  },
  importFormats() {
    return request('/api/import/formats')
  },
  listTheory() {
    return request('/api/theory')
  },
  getTheory(slug) {
    return request(`/api/theory/${encodeURIComponent(slug)}`)
  },
  theorySvgUrl(slug) {
    return `/api/theory/${encodeURIComponent(slug)}/svg`
  },
  async importFile(file, fields = {}, save = false) {
    const body = new FormData()
    body.append('file', file)
    body.append('save', save ? 'true' : 'false')
    for (const [key, value] of Object.entries(fields)) {
      if (value === undefined || value === null || value === '') continue
      body.append(key, String(value))
    }
    const res = await fetch('/api/import', { method: 'POST', body })
    if (!res.ok) {
      throw new Error(await parseError(res))
    }
    return res.json()
  },
}
