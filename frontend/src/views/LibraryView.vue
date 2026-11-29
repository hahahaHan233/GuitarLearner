<template>
  <section>
    <div class="view-header">
      <div>
        <h1>谱库</h1>
        <p class="lede">练习谱一览，调性、变调夹和调弦一目了然。</p>
      </div>
      <RouterLink class="btn primary" to="/tabs/new">新增曲谱</RouterLink>
    </div>

    <form class="search-bar" role="search" @submit.prevent="runSearch">
      <input
        v-model="query"
        type="search"
        placeholder="按曲名或艺人搜索"
        aria-label="按曲名或艺人搜索"
        @input="scheduleSearch"
      />
      <button type="submit">搜索</button>
    </form>

    <p v-if="error" class="banner error">{{ error }}</p>
    <p v-else-if="loading" class="hint">正在打开谱库…</p>

    <div v-else-if="tabs.length === 0" class="empty-state">
      <h2>{{ query ? '没有找到符合条件的曲谱。' : '谱库还是空的。' }}</h2>
      <p>{{ query ? '换个曲名或艺人再试试看。' : '可以粘贴练习谱，或导入文件来新增曲谱。' }}</p>
      <RouterLink v-if="!query" class="btn primary" to="/tabs/new">新增曲谱</RouterLink>
    </div>

    <div v-else class="card-grid">
      <RouterLink
        v-for="tab in tabs"
        :key="tab.id"
        class="sheet-card"
        :to="{ name: 'sheet', params: { id: tab.id } }"
      >
        <h2>{{ tab.title }}</h2>
        <p class="artist">{{ tab.artist }}</p>
        <div class="stamp-row">
          <span class="stamp">调性 {{ tab.key }}</span>
          <span v-if="tab.play && tab.play !== tab.key" class="stamp">演奏调 {{ tab.play }}</span>
          <span class="stamp green">变调夹 {{ capoLabel(tab.capo, { chinese: true }) }}</span>
          <span class="stamp brass">{{ tab.tuning }}</span>
        </div>
        <div class="card-foot">
          <span>{{ tab.note_count }} 条批注</span>
          <span>{{ formatWhen(tab.created_at) }}</span>
        </div>
      </RouterLink>
    </div>
  </section>
</template>

<script setup>
import { onMounted, ref } from 'vue'
import { api } from '../api'
import { capoLabel, formatWhen } from '../format'

const tabs = ref([])
const query = ref('')
const loading = ref(false)
const error = ref('')
let timer = null

async function load() {
  loading.value = true
  error.value = ''
  try {
    tabs.value = await api.listTabs(query.value.trim())
  } catch (err) {
    error.value = err.message || '谱库加载失败。'
    tabs.value = []
  } finally {
    loading.value = false
  }
}

function runSearch() {
  if (timer) clearTimeout(timer)
  load()
}

function scheduleSearch() {
  if (timer) clearTimeout(timer)
  timer = setTimeout(load, 220)
}

onMounted(load)
</script>
