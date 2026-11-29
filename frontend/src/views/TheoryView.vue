<template>
  <section>
    <div class="view-header">
      <div>
        <h1>乐理</h1>
        <p class="lede">基础知识单独存放，不和曲谱库混在一起。先从十二个大调的指板位置看起，再对照唱名、音阶走向和半音关系。</p>
      </div>
    </div>

    <p v-if="error" class="banner error">{{ error }}</p>
    <p v-else-if="loading" class="hint">正在打开乐理笔记…</p>

    <div v-else-if="!total" class="empty-state">
      <h2>还没有乐理内容。</h2>
      <p>启动应用时会自动写入官方的指板与音阶图。</p>
    </div>

    <div v-else class="theory-home">
      <section v-if="majorGroup" class="theory-group is-major-scales">
        <header class="theory-group-head">
          <h2>{{ majorGroup.title }}</h2>
          <p v-if="majorGroup.lede" class="lede">{{ majorGroup.lede }}</p>
        </header>
        <div class="theory-key-grid">
          <RouterLink
            v-for="item in majorGroup.items"
            :key="item.slug"
            class="theory-key-card"
            :to="{ name: 'theory-detail', params: { slug: item.slug } }"
          >
            <div class="theory-key-name">
              <span class="theory-key-letter">{{ item.key_name || item.title }}</span>
              <span class="theory-key-label">大调</span>
            </div>
            <div class="theory-thumb">
              <img
                :src="api.theorySvgUrl(item.slug)"
                :alt="item.title"
                loading="lazy"
              />
            </div>
            <p class="theory-card-hint">查看指板音阶图</p>
          </RouterLink>
        </div>
      </section>

      <section v-if="otherGroups.length" class="theory-group is-topics">
        <header class="theory-group-head">
          <h2>指板、走向与音程</h2>
          <p class="lede">唱名对照、F 大调走位、十二个大调的上下行，以及半音与全音的数轴。</p>
        </header>
        <div class="theory-topic-grid">
          <RouterLink
            v-for="item in otherItems"
            :key="item.slug"
            class="theory-topic-card"
            :to="{ name: 'theory-detail', params: { slug: item.slug } }"
          >
            <div class="theory-thumb wide">
              <img
                :src="api.theorySvgUrl(item.slug)"
                :alt="item.title"
                loading="lazy"
              />
            </div>
            <h3>{{ item.title }}</h3>
            <p>{{ item.summary }}</p>
          </RouterLink>
        </div>
      </section>
    </div>
  </section>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { api } from '../api'

const groups = ref([])
const total = ref(0)
const loading = ref(false)
const error = ref('')
const majorGroup = computed(() => groups.value.find((group) => group.category === 'major-scales') || null)
const otherGroups = computed(() => groups.value.filter((group) => group.category !== 'major-scales'))
const otherItems = computed(() => otherGroups.value.flatMap((group) => group.items || []))

async function load() {
  loading.value = true
  error.value = ''
  try {
    const body = await api.listTheory()
    groups.value = body.groups || []
    total.value = body.total || 0
  } catch (err) {
    error.value = err.message || '乐理内容加载失败。'
    groups.value = []
    total.value = 0
  } finally {
    loading.value = false
  }
}

onMounted(load)
</script>

