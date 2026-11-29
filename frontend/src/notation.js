export function beatsOf(system) {
  const signature = system?.time_signature
  return Array.isArray(signature) && signature[0] ? Number(signature[0]) : 4
}

export function unitOf(system) {
  const signature = system?.time_signature
  return Array.isArray(signature) && signature[1] ? Number(signature[1]) : 4
}

export function durationParts(duration) {
  const values = [4, 2, 1, 0.5, 0.25]
  for (const base of values) {
    if (Math.abs(duration - base * 1.5) < 0.02) return { base, dots: 1 }
    if (Math.abs(duration - base) < 0.02) return { base, dots: 0 }
  }
  if (duration > 2) return { base: 2, dots: duration >= 3 ? 1 : 0 }
  if (duration > 1) return { base: 1, dots: 0 }
  if (duration > 0.5) return { base: 0.5, dots: 0 }
  return { base: 0.25, dots: 0 }
}

export function isBeamable(duration) {
  return durationParts(duration).base <= 0.5
}

export function splitRest(start, duration) {
  const rests = []
  let cursor = start
  let remaining = duration
  const values = [2, 1, 0.5, 0.25]
  while (remaining > 0.12) {
    const choice =
      values.find((value) => value <= remaining + 0.001 && (cursor % value < 0.001 || cursor % 1 < 0.001)) ||
      values.find((value) => value <= remaining + 0.001) ||
      0.25
    rests.push({ beat: cursor, duration: choice })
    cursor += choice
    remaining -= choice
  }
  return rests
}

export function restsInMeasure(events, beats) {
  const items = [...(events || [])].sort((a, b) => a.beat - b.beat)
  const rests = []
  let cursor = 0
  for (const event of items) {
    if (event.beat > cursor + 0.05) {
      rests.push(...splitRest(cursor, event.beat - cursor))
    }
    cursor = Math.max(cursor, event.beat + event.duration)
  }
  if (cursor < beats - 0.05) {
    rests.push(...splitRest(cursor, beats - cursor))
  }
  return rests
}

export function beamGroups(events, beats) {
  const items = [...(events || [])]
    .filter((event) => (event.notes || []).length && isBeamable(event.duration))
    .sort((a, b) => a.beat - b.beat)
  const groups = []
  let current = []
  const half = beats / 2

  const flush = () => {
    if (current.length) groups.push(current)
    current = []
  }

  for (const event of items) {
    if (current.length) {
      const previous = current[current.length - 1]
      const previousHalf = Math.floor((previous.beat + 1e-6) / half)
      const thisHalf = Math.floor((event.beat + 1e-6) / half)
      const gap = event.beat - (previous.beat + previous.duration)
      if (previousHalf !== thisHalf || gap > 0.06) flush()
    }
    current.push(event)
  }
  flush()
  return groups.filter((group) => group.length >= 2)
}

export function fretOnString(event, stringNumber) {
  const notes = event.notes || []
  return notes.find((note) => Number(note.string) === stringNumber) || null
}

export function hasMusic(document) {
  if (!document) return false
  const systems = document.systems || []
  return systems.some((system) => (system.measures || []).some((measure) => (measure.events || []).length))
}
