<template>
  <div class="page-shell">
    <header class="masthead">
      <RouterLink to="/" class="wordmark">
        <span class="wordmark-kicker">练习谱册</span>
        <span class="wordmark-title">Guitar Leaner</span>
      </RouterLink>
      <nav class="nav">
        <RouterLink to="/" class="nav-link">谱库</RouterLink>
        <RouterLink
          to="/theory"
          class="nav-link"
          :class="{ 'router-link-exact-active': isTheory }"
        >乐理</RouterLink>
        <RouterLink to="/tabs/new" class="nav-link nav-link-accent">新增曲谱</RouterLink>
      </nav>
    </header>
    <main class="page-main">
      <RouterView />
    </main>
    <footer class="colophon">
      本地练习谱与乐理笔记，不含商业歌曲目录。
    </footer>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { useRoute } from 'vue-router'

const route = useRoute()
const isTheory = computed(() => route.path.startsWith('/theory'))
</script>
