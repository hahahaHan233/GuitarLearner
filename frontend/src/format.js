export function formatWhen(iso) {
  if (!iso) return ''
  return new Date(iso).toLocaleString('zh-CN', {
    timeZone: 'Asia/Shanghai',
    year: 'numeric',
    month: 'numeric',
    day: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
    hour12: false,
  })
}

export function hasCjk(value) {
  return /[\u3400-\u9FFF\uF900-\uFAFF]/.test(String(value || ''))
}

export function documentHasCjk(document, extras = []) {
  const header = document?.header || {}
  const parts = [
    header.title,
    header.artist,
    header.credit,
    header.key,
    header.play,
    ...extras,
  ]
  for (const section of document?.lyric_sections || []) {
    parts.push(section.label)
    for (const line of section.lines || []) {
      for (const segment of line.segments || []) {
        parts.push(segment.text, segment.chord)
      }
    }
  }
  return parts.some((part) => hasCjk(part))
}

export function capoLabel(capo, { chinese = true } = {}) {
  const value = Number(capo)
  if (chinese) {
    return value ? `第 ${value} 品` : '无'
  }
  if (!value) return 'None'
  return `Fret ${value}`
}

export function formatSectionLabel(label) {
  const text = String(label || '').trim()
  if (!text) return text
  if (/^[《【「『\[（(]/.test(text)) return text
  if (hasCjk(text)) return `《${text}》`
  return `[${text}]`
}
