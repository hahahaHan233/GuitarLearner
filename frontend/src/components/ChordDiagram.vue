<template>
  <figure class="chord-diagram">
    <svg
      :viewBox="`0 0 ${width} ${height}`"
      :width="width"
      :height="height"
      role="img"
      :aria-label="`${name} chord diagram`"
    >
      <text class="chord-name" :x="width / 2" y="13" text-anchor="middle">{{ name }}</text>

      <!-- Open / mute marks, strings drawn low-E (left) to high-e (right) -->
      <g v-for="(fret, index) in displayFrets" :key="'xo-' + index">
        <text
          v-if="fret === 'x'"
          class="xo"
          :x="stringX(index)"
          :y="nutY - 5"
          text-anchor="middle"
        >x</text>
        <circle
          v-else-if="Number(fret) === 0"
          class="open-o"
          :cx="stringX(index)"
          :cy="nutY - 7"
          r="3.1"
        />
      </g>

      <!-- Nut or first-fret marker -->
      <line
        v-if="baseFret <= 1"
        class="nut"
        :x1="stringX(0)"
        :y1="nutY"
        :x2="stringX(5)"
        :y2="nutY"
      />
      <g v-else>
        <text class="base-fret" :x="stringX(0) - 8" :y="nutY + fretGap * 0.7" text-anchor="middle">{{ baseFret }}</text>
        <line class="fret-line" :x1="stringX(0)" :y1="nutY" :x2="stringX(5)" :y2="nutY" />
      </g>

      <!-- Fret lines and strings -->
      <line
        v-for="n in fretCount"
        :key="'fret-' + n"
        class="fret-line"
        :x1="stringX(0)"
        :y1="nutY + n * fretGap"
        :x2="stringX(5)"
        :y2="nutY + n * fretGap"
      />
      <line
        v-for="n in 6"
        :key="'str-' + n"
        class="string-line"
        :x1="stringX(n - 1)"
        :y1="nutY"
        :x2="stringX(n - 1)"
        :y2="nutY + fretCount * fretGap"
      />

      <!-- Barre, if one finger covers three or more adjacent strings -->
      <rect
        v-for="(barre, index) in barres"
        :key="'barre-' + index"
        class="barre"
        :x="stringX(barre.left) - 5"
        :y="dotY(barre.relative) - 5"
        :width="stringX(barre.right) - stringX(barre.left) + 10"
        height="10"
        rx="5"
      />

      <!-- Finger dots. displayFrets is low-E first, so index 0 is string 6. -->
      <g v-for="(fret, index) in displayFrets" :key="'dot-' + index">
        <g v-if="Number(fret) > 0">
          <circle
            class="dot"
            :cx="stringX(index)"
            :cy="dotY(Number(fret) - baseFret + 1)"
            r="5.1"
          />
          <text
            v-if="fingerAt(index)"
            class="finger"
            :x="stringX(index)"
            :y="dotY(Number(fret) - baseFret + 1) + 0.5"
            text-anchor="middle"
            dominant-baseline="middle"
          >{{ fingerAt(index) }}</text>
        </g>
      </g>
    </svg>
  </figure>
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({
  name: { type: String, required: true },
  baseFret: { type: Number, default: 1 },
  frets: { type: Array, required: true },
  fingers: { type: Array, default: null },
})

const paddingX = 16
const nutY = 26
const fretGap = 11
const width = 72

const displayFrets = computed(() => [...(props.frets || [])].slice(0, 6).reverse())
const displayFingers = computed(() => {
  if (!props.fingers) return [null, null, null, null, null, null]
  return [...props.fingers].slice(0, 6).reverse()
})

const relativeMax = computed(() => {
  let max = 4
  for (const fret of props.frets || []) {
    const value = Number(fret)
    if (Number.isFinite(value) && value > 0) {
      max = Math.max(max, value - props.baseFret + 1)
    }
  }
  return Math.min(6, Math.max(4, max))
})

const fretCount = computed(() => relativeMax.value)
const height = computed(() => nutY + fretCount.value * fretGap + 8)

function stringX(index) {
  const inner = 40
  return paddingX + (index * inner) / 5
}

function dotY(relativeFret) {
  return nutY + (relativeFret - 0.5) * fretGap
}

function fingerAt(index) {
  const value = displayFingers.value[index]
  return value && value > 0 ? value : null
}

const barres = computed(() => {
  const found = []
  const fingers = displayFingers.value
  const frets = displayFrets.value
  const used = new Set()
  for (let i = 0; i < 6; i += 1) {
    const finger = fingers[i]
    const fret = Number(frets[i])
    if (!finger || !fret || used.has(i)) continue
    let right = i
    for (let j = i + 1; j < 6; j += 1) {
      if (fingers[j] === finger && Number(frets[j]) === fret) {
        right = j
        used.add(j)
      } else if (right > i) {
        break
      } else {
        break
      }
    }
    if (right - i >= 2) {
      found.push({ left: i, right, relative: fret - props.baseFret + 1, finger })
    }
  }
  return found
})
</script>

<style scoped>
.chord-diagram {
  margin: 0;
  display: flex;
  flex-direction: column;
  align-items: center;
}
.chord-name {
  font-family: "Fraunces", "Times New Roman", serif;
  font-style: italic;
  font-weight: 700;
  font-size: 13px;
  fill: #1c1610;
}
.xo {
  font-family: "Source Sans 3", sans-serif;
  font-size: 9px;
  fill: #1c1610;
}
.open-o {
  fill: none;
  stroke: #1c1610;
  stroke-width: 1.15;
}
.nut {
  stroke: #1c1610;
  stroke-width: 3.4;
  stroke-linecap: square;
}
.fret-line,
.string-line {
  stroke: #1c1610;
  stroke-width: 0.9;
}
.base-fret {
  font-family: "Source Sans 3", sans-serif;
  font-size: 10px;
  font-weight: 600;
  fill: #1c1610;
}
.dot,
.barre {
  fill: #1c1610;
}
.finger {
  font-family: "Source Sans 3", sans-serif;
  font-size: 8px;
  font-weight: 700;
  fill: #fbf6e8;
}
</style>
