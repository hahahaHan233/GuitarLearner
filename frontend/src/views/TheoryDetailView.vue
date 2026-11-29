<template>
  <section v-if="error && !item" class="banner error">
    {{ error }}
    <div class="inline-actions">
      <RouterLink class="btn" to="/theory">返回乐理</RouterLink>
    </div>
  </section>

  <section v-else-if="!item">
    <p class="hint">正在打开这篇乐理笔记…</p>
  </section>

  <section v-else class="theory-detail">
    <nav class="crumbs" aria-label="面包屑">
      <RouterLink to="/theory">乐理</RouterLink>
      <span class="crumb-sep" aria-hidden="true">/</span>
      <span class="crumb-here">{{ groupTitle }}</span>
    </nav>

    <article class="theory-plate">
      <header class="theory-plate-head">
        <p v-if="item.key_name" class="theory-kicker">{{ item.key_name }} 大调</p>
        <h1>{{ item.title }}</h1>
        <p v-if="item.summary" class="lede">{{ item.summary }}</p>
        <p v-if="item.body" class="theory-body">{{ item.body }}</p>
      </header>

      <figure
        v-if="item.has_svg !== false"
        class="theory-figure"
        :class="{ 'is-fretboard': isFretboard }"
      >
        <img
          :src="api.theorySvgUrl(item.slug)"
          :alt="`${item.title}图解`"
        />
      </figure>
    </article>
  </section>
</template>

<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import { api } from '../api'

const props = defineProps({
  slug: { type: String, required: true },
})

const GROUP_TITLES = {
  'major-scales': '12 个大调：吉他指板音阶顺序图',
  solfege: '音名与唱名',
  'scale-path': '音阶走向',
  'scales-up-down': '大调上行与下行',
  'note-line': '音名与半音',
}

const item = ref(null)
const error = ref('')
const groupTitle = computed(() => GROUP_TITLES[item.value?.category] || '乐理')
const isFretboard = computed(() => ['major-scales', 'solfege'].includes(item.value?.category))

async function load() {
  error.value = ''
  item.value = null
  try {
    item.value = await api.getTheory(props.slug)
  } catch (err) {
    item.value = null
    error.value = err.message || '无法打开这篇乐理内容。'
  }
}

onMounted(load)
watch(() => props.slug, load)
</script>

<style scoped>
.crumbs {
  display: flex;
  flex-wrap: wrap;
  align-items: baseline;
  gap: 0.45rem;
  margin: 0 0 24px;
  font-family: var(--font-ui);
  font-size: 0.95rem;
  line-height: 1.4;
  color: var(--ink-soft);
}

.crumbs a {
  color: var(--stamp);
  text-decoration: none;
}

.crumbs a:hover {
  color: var(--danger);
}

.crumb-sep {
  color: var(--brass);
}

.theory-figure {
  margin: 30px 0 0;
  padding: 0;
  background: transparent;
  border: 0;
}

.theory-figure img {
  background: transparent;
}

.theory-figure.is-fretboard {
  max-width: 100%;
  overflow: hidden;
}

.theory-figure.is-fretboard img {
  display: block;
  width: 100%;
  max-width: 100%;
  height: auto;
}
</style>

