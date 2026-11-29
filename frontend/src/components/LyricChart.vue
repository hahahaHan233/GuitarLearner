<template>
  <div v-if="sections.length" class="lyric-chart">
    <section v-for="(section, sIdx) in sections" :key="sIdx" class="lyric-section">
      <h3 class="lyric-label">
        <span v-if="section.mark" class="rehearsal-mark">{{ section.mark }}</span>
        <span class="lyric-label-text">{{ formatSectionLabel(section.label) }}</span>
      </h3>
      <div v-for="(line, lIdx) in section.lines || []" :key="lIdx" class="lyric-line">
        <span v-if="line.mark" class="rehearsal-mark">{{ line.mark }}</span>
        <div
          v-for="(segment, i) in line.segments || []"
          :key="i"
          class="lyric-seg"
        >
          <div class="lyric-chord">{{ segment.chord || '\u00a0' }}</div>
          <div class="lyric-text">{{ segment.text || '\u00a0' }}</div>
        </div>
        <span v-if="line.repeat" class="lyric-repeat">x{{ line.repeat }}</span>
      </div>
    </section>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { formatSectionLabel } from '../format'

const props = defineProps({
  document: { type: Object, required: true },
})

const sections = computed(() => props.document?.lyric_sections || [])
</script>
