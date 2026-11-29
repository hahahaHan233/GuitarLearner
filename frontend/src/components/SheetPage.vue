<template>
  <article
    v-if="document"
    class="sheet-plate"
    :class="{ 'is-cjk': isCjk }"
    :lang="isCjk ? 'zh-Hans' : 'en'"
  >
    <header class="lead-header">
      <div class="lead-left">
        <p v-if="header.credit" class="lead-credit">{{ header.credit }}</p>
        <p v-if="header.tuning" class="lead-meta-line">{{ tuningLabel }}</p>
        <p class="lead-meta-line">{{ capoLine }}</p>
      </div>
      <div class="lead-center">
        <h1 class="lead-title">{{ header.title || title }}</h1>
        <p class="lead-artist">{{ header.artist || artist }}</p>
      </div>
      <div class="lead-right">
        <p><span class="lead-k">KEY</span>: {{ header.key || songKey }}</p>
        <p><span class="lead-k">PLAY</span>: {{ header.play || header.key || play || songKey }}</p>
      </div>
    </header>

    <div v-if="diagrams.length" class="diagram-row">
      <ChordDiagram
        v-for="(diagram, index) in diagrams"
        :key="diagram.name + '-' + index"
        :name="diagram.name"
        :base-fret="diagram.base_fret || 1"
        :frets="diagram.frets"
        :fingers="diagram.fingers"
      />
    </div>

    <TabStaff v-if="hasMusic(document)" :document="document" />
    <p v-else-if="fallbackContent" class="hint">
      这份曲谱还没有结构化六线谱。请编辑并解析谱面文本，即可排版。
    </p>

    <LyricChart :document="document" />
  </article>
</template>

<script setup>
import { computed } from 'vue'
import ChordDiagram from './ChordDiagram.vue'
import TabStaff from './TabStaff.vue'
import LyricChart from './LyricChart.vue'
import { capoLabel, documentHasCjk } from '../format'
import { hasMusic } from '../notation'

const props = defineProps({
  document: { type: Object, required: true },
  title: { type: String, default: '' },
  artist: { type: String, default: '' },
  songKey: { type: String, default: '' },
  play: { type: String, default: '' },
  capo: { type: Number, default: 0 },
  fallbackContent: { type: String, default: '' },
})

const header = computed(() => props.document?.header || {})
const diagrams = computed(() => props.document?.diagrams || [])
const isCjk = computed(() =>
  documentHasCjk(props.document, [props.title, props.artist, props.songKey, props.play]),
)

const tuningLabel = computed(() => {
  const tuning = header.value.tuning
  if (!tuning) return ''
  return `调弦：${tuning}`
})

const capoLine = computed(() => {
  const value = header.value.capo ?? props.capo
  return `变调夹：${capoLabel(value, { chinese: true })}`
})
</script>
