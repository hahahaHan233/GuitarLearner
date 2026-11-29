<template>
  <div class="tab-staff" v-if="systems.length">
    <svg
      v-for="(system, systemIndex) in laidOut"
      :key="systemIndex"
      class="staff-svg"
      :viewBox="`0 0 ${system.width} ${system.height}`"
      :aria-label="`Tablature system ${systemIndex + 1}`"
      role="img"
      preserveAspectRatio="xMidYMin meet"
    >
      <!-- TAB clef + time signature on the first system -->
      <g v-if="system.showClef">
        <text
          v-for="(letter, i) in ['T', 'A', 'B']"
          :key="letter"
          class="tab-clef"
          :x="system.clefX"
          :y="system.staffTop + 10 + i * lineGap"
          text-anchor="middle"
        >{{ letter }}</text>
        <text class="time-num" :x="system.timeX" :y="system.staffTop + lineGap * 2 - 2" text-anchor="middle">{{ system.beats }}</text>
        <text class="time-num" :x="system.timeX" :y="system.staffTop + lineGap * 4 - 2" text-anchor="middle">{{ system.unit }}</text>
      </g>

      <!-- Staff lines -->
      <line
        v-for="s in 6"
        :key="'line-' + s"
        class="staff-line"
        :x1="system.staffLeft"
        :y1="stringY(system, s)"
        :x2="system.staffRight"
        :y2="stringY(system, s)"
      />

      <!-- Left cap of the system -->
      <line
        class="barline"
        :x1="system.staffLeft"
        :y1="stringY(system, 1)"
        :x2="system.staffLeft"
        :y2="stringY(system, 6)"
      />

      <g v-for="bar in system.bars" :key="'bar-' + bar.number">
        <text class="measure-no" :x="bar.x + 6" :y="system.staffTop - 26">{{ bar.number }}</text>

        <text
          v-for="(chord, cIdx) in bar.chords"
          :key="'ch-' + cIdx"
          class="chord-sym"
          :x="beatX(bar, chord.beat)"
          :y="system.staffTop - 12"
          text-anchor="middle"
        >{{ chord.name }}</text>

        <!-- Fret numbers on the staff -->
        <g v-for="(event, eIdx) in bar.events" :key="'ev-' + eIdx">
          <text
            v-for="(note, nIdx) in event.notes"
            :key="'n-' + nIdx"
            class="fret-num"
            :class="{ wide: Number(note.fret) >= 10 }"
            :x="beatX(bar, event.beat)"
            :y="stringY(system, Number(note.string))"
            text-anchor="middle"
            dominant-baseline="middle"
          >{{ note.fret }}</text>
          <text
            v-if="eventTechnique(event)"
            class="technique"
            :x="beatX(bar, event.beat) + 9"
            :y="stringY(system, Number(event.notes[0].string)) + 9"
          >{{ eventTechnique(event) }}</text>
        </g>

        <!-- Rhythm stems, heads, dots, flags, beams, rests -->
        <g class="rhythm">
          <g v-for="(event, eIdx) in bar.events" :key="'ry-' + eIdx">
            <ellipse
              v-if="durationParts(event.duration).base < 4"
              class="rhead"
              :class="{ open: durationParts(event.duration).base >= 2 }"
              :cx="beatX(bar, event.beat)"
              :cy="system.stemStart"
              :rx="4.2"
              :ry="3"
            />
            <line
              v-if="durationParts(event.duration).base < 4"
              class="stem"
              :x1="stemX(bar, event)"
              :y1="system.stemStart"
              :x2="stemX(bar, event)"
              :y2="stemEnd(system, event, bar)"
            />
            <circle
              v-if="durationParts(event.duration).dots"
              class="rdot"
              :cx="beatX(bar, event.beat) + 8"
              :cy="system.stemStart"
              r="1.5"
            />
            <path
              v-if="showFlag(bar, event)"
              class="flag"
              :d="flagPath(bar, event, system)"
            />
          </g>

          <path
            v-for="(beam, bIdx) in bar.beams"
            :key="'beam-' + bIdx"
            class="beam"
            :d="beamPath(beam)"
          />
          <path
            v-for="(beam, bIdx) in bar.secondaryBeams"
            :key="'sbeam-' + bIdx"
            class="beam slim"
            :d="beamPath(beam)"
          />

          <g v-for="(rest, rIdx) in bar.rests" :key="'rest-' + rIdx">
            <g :transform="`translate(${beatX(bar, rest.beat)}, ${system.stemStart + 6})`">
              <path v-if="rest.duration >= 2" class="rest-bar" d="M-6 0 h12 v3.5 h-12 z" />
              <path v-else-if="rest.duration >= 1" class="rest-quarter" :d="QUARTER_REST" />
              <path v-else class="rest-eighth" :d="EIGHTH_REST" />
            </g>
          </g>
        </g>

        <!-- Barline at the right of the measure -->
        <line
          class="barline"
          :class="{ final: bar.endBar === 'final' || bar.endBar === 'double' }"
          :x1="bar.right"
          :y1="stringY(system, 1)"
          :x2="bar.right"
          :y2="stringY(system, 6)"
        />
        <line
          v-if="bar.endBar === 'final'"
          class="barline thick"
          :x1="bar.right + 4"
          :y1="stringY(system, 1)"
          :x2="bar.right + 4"
          :y2="stringY(system, 6)"
        />
        <line
          v-else-if="bar.endBar === 'double'"
          class="barline"
          :x1="bar.right + 3.5"
          :y1="stringY(system, 1)"
          :x2="bar.right + 3.5"
          :y2="stringY(system, 6)"
        />
      </g>
    </svg>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { beamGroups, beatsOf, durationParts, restsInMeasure, unitOf } from '../notation'

const props = defineProps({
  document: { type: Object, required: true },
})

const lineGap = 13
const STAFF_TOP = 44
const STEM_LEN = 20
const BAR_W = 230
const LEFT = 10
const RIGHT = 14
const CLEF_W = 24
const TIME_W = 24

const QUARTER_REST = 'M 2 -11 C 6 -8 6 -3 1 0 C 7 4 3 10 -2 8 C 2 4 -2 1 -3 -2 C 2 -3 0 -8 2 -11 Z'
const EIGHTH_REST = 'M -1 -8 C 6 -6 7 0 1 3 L 0 12 M 1 3 C 6 1 6 -4 -1 -2'

const systems = computed(() => props.document?.systems || [])

function stringY(system, stringNumber) {
  return system.staffTop + (Number(stringNumber) - 1) * lineGap
}

function beatX(bar, beat) {
  const inset = 18
  const inner = bar.width - inset - 16
  return bar.x + inset + (Number(beat) / bar.beats) * inner
}

function stemX(bar, event) {
  return beatX(bar, event.beat) + 4.2
}

function stemEnd(system, event, _bar) {
  const { base } = durationParts(event.duration)
  const extra = base <= 0.25 ? 4 : 0
  return system.stemStart + STEM_LEN + extra
}

function eventTechnique(event) {
  const note = (event.notes || []).find((item) => item.technique)
  return note ? note.technique : ''
}

function showFlag(bar, event) {
  if (!durationParts(event.duration).base || durationParts(event.duration).base > 0.5) return false
  return !bar.beamedIds.has(eventKey(event))
}

function eventKey(event) {
  return `${event.beat}:${event.duration}:${(event.notes || []).map((n) => n.string + '.' + n.fret).join(',')}`
}

function flagPath(bar, event, system) {
  const x = stemX(bar, event)
  const y = stemEnd(system, event, bar)
  const { base } = durationParts(event.duration)
  let path = `M ${x} ${y} c 1 2 8 3 9 -3 c 0 7 -6 11 -9 12`
  if (base <= 0.25) {
    path += ` M ${x} ${y - 5} c 1 2 8 3 9 -3`
  }
  return path
}

function beamPath(beam) {
  const { x1, y1, x2, y2, thickness } = beam
  const t = thickness / 2
  return `M ${x1} ${y1 - t} L ${x2} ${y2 - t} L ${x2} ${y2 + t} L ${x1} ${y1 + t} Z`
}

const laidOut = computed(() => {
  return systems.value.map((system, systemIndex) => {
    const beats = beatsOf(system)
    const unit = unitOf(system)
    const measures = system.measures || []
    const showClef = systemIndex === 0
    const staffLeft = LEFT + CLEF_W + TIME_W + 8
    const staffTop = STAFF_TOP
    const stemStart = staffTop + lineGap * 5 + 18
    const height = stemStart + STEM_LEN + 22
    const bars = []
    let x = staffLeft
    measures.forEach((measure) => {
      const width = BAR_W
      const events = [...(measure.events || [])].sort((a, b) => a.beat - b.beat)
      const groups = beamGroups(events, beats)
      const beamedIds = new Set()
      const beams = []
      const secondaryBeams = []
      const barRef = { x, width, beats }
      groups.forEach((group) => {
        group.forEach((event) => beamedIds.add(eventKey(event)))
        const first = group[0]
        const last = group[group.length - 1]
        const x1 = stemX(barRef, first)
        const x2 = stemX(barRef, last)
        const y = stemStart + STEM_LEN
        beams.push({ x1, y1: y, x2, y2: y, thickness: 3.2 })
        if (group.some((event) => durationParts(event.duration).base <= 0.25)) {
          secondaryBeams.push({ x1, y1: y - 5, x2, y2: y - 5, thickness: 2.2 })
        }
      })
      bars.push({
        number: measure.number,
        x,
        width,
        right: x + width,
        beats,
        events,
        chords: measure.chords || [],
        endBar: measure.end_bar || 'single',
        rests: restsInMeasure(events, beats),
        beams,
        secondaryBeams,
        beamedIds,
      })
      x += width
    })
    const staffRight = bars.length ? bars[bars.length - 1].right + (bars[bars.length - 1].endBar === 'final' ? 4 : 0) : staffLeft
    return {
      staffTop,
      staffLeft,
      staffRight,
      stemStart,
      beats,
      unit,
      showClef,
      clefX: LEFT + 12,
      timeX: LEFT + CLEF_W + 18,
      bars,
      width: Math.max(staffRight + RIGHT, 640),
      height,
    }
  })
})
</script>

<style scoped>
.tab-staff {
  width: 100%;
  display: flex;
  flex-direction: column;
  gap: 0.45rem;
  margin: 0.15rem 0 0.4rem;
}
.staff-svg {
  width: 100%;
  height: auto;
  display: block;
  overflow: visible;
}
.staff-line {
  stroke: #2a241c;
  stroke-width: 1;
  fill: none;
}
.barline {
  stroke: #1c1610;
  stroke-width: 1.15;
  fill: none;
}
.barline.thick {
  stroke-width: 3.6;
  stroke-linecap: square;
}
.tab-clef {
  font-family: "Source Serif 4", Georgia, serif;
  font-weight: 700;
  font-size: 13px;
  fill: #1c1610;
}
.time-num {
  font-family: "Fraunces", "Times New Roman", serif;
  font-weight: 700;
  font-size: 20px;
  fill: #1c1610;
}
.measure-no {
  font-family: "Source Sans 3", sans-serif;
  font-size: 10px;
  fill: #6a5c46;
}
.chord-sym {
  font-family: "Fraunces", "Times New Roman", serif;
  font-style: italic;
  font-weight: 700;
  font-size: 15px;
  fill: #1c1610;
}
.fret-num {
  font-family: "IBM Plex Mono", ui-monospace, monospace;
  font-size: 13px;
  font-weight: 600;
  fill: #1c1610;
  stroke: #fbf6e8;
  stroke-width: 3.2px;
  paint-order: stroke;
  stroke-linejoin: round;
}
.fret-num.wide {
  font-size: 11px;
}
.technique {
  font-family: "Source Sans 3", sans-serif;
  font-size: 8px;
  font-style: italic;
  fill: #4a4034;
}
.rhead {
  fill: #1c1610;
  transform-box: fill-box;
  transform-origin: center;
  transform: rotate(-25deg);
}
.rhead.open {
  fill: #fbf6e8;
  stroke: #1c1610;
  stroke-width: 1.2;
}
.stem,
.flag,
.beam,
.rest-eighth,
.rest-quarter,
.rest-bar,
.rdot {
  fill: #1c1610;
  stroke: #1c1610;
}
.stem {
  stroke-width: 1.15;
}
.flag {
  fill: none;
  stroke-width: 1.2;
  stroke-linecap: round;
}
.beam {
  stroke: none;
}
.rdot {
  stroke: none;
}
.rest-bar {
  stroke: none;
}
.rest-quarter,
.rest-eighth {
  fill: #1c1610;
  stroke: #1c1610;
  stroke-width: 1.05;
  stroke-linejoin: round;
  stroke-linecap: round;
}
</style>
