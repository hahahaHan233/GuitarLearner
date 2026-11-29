<template>
  <section v-if="error && !tab" class="banner error">
    {{ error }}
    <div class="inline-actions">
      <RouterLink class="btn" to="/">返回谱库</RouterLink>
    </div>
  </section>

  <section v-else-if="!tab">
    <p class="hint">正在打开曲谱…</p>
  </section>

  <section v-else>
    <div class="sheet-tools">
      <RouterLink class="btn ghost" to="/">谱库</RouterLink>
      <span class="sheet-tools-spacer"></span>
      <RouterLink class="btn" :to="{ name: 'edit-tab', params: { id: tab.id } }">编辑</RouterLink>
      <button type="button" class="danger" @click="confirmDelete = true">删除</button>
    </div>

    <SheetPage
      :document="tab.document || emptyDocument"
      :title="tab.title"
      :artist="tab.artist"
      :song-key="tab.key"
      :play="tab.play"
      :capo="tab.capo"
      :fallback-content="tab.content"
    />

    <section class="sheet-meta">
      <h2>元数据信息</h2>
      <p>
        录入于 {{ formatWhen(tab.created_at) }}
        <template v-if="tab.updated_at && tab.updated_at !== tab.created_at">
          · 修订于 {{ formatWhen(tab.updated_at) }}
        </template>
        · 上海时间
      </p>
    </section>

    <div class="notes-panel">
      <h2>批注</h2>
      <p v-if="noteError" class="banner error">{{ noteError }}</p>
      <p v-if="notes.length === 0" class="hint">这张谱还没有批注。</p>
      <ul v-else class="note-list">
        <li v-for="note in notes" :key="note.id" class="note-item">
          <span class="note-meta">{{ formatWhen(note.created_at) }}</span>
          <p class="note-body">{{ note.content }}</p>
          <button type="button" class="ghost" @click="askDeleteNote(note)">删除</button>
        </li>
      </ul>
      <form class="note-form" @submit.prevent="addNote">
        <label>
          写一条批注
          <textarea v-model="draft" rows="3" required placeholder="指法提醒、速度记号，或随便记一笔…"></textarea>
        </label>
        <div class="inline-actions">
          <button type="submit" class="primary" :disabled="savingNote">{{ savingNote ? '保存中…' : '添加批注' }}</button>
        </div>
      </form>
    </div>

    <ConfirmDialog
      v-model:open="confirmDelete"
      title="删除这张曲谱？"
      message="曲谱和其中的批注都会从谱库中移除。"
      confirm-label="删除曲谱"
      @confirm="removeTab"
    />
    <ConfirmDialog
      v-model:open="confirmNote"
      title="删除这条批注？"
      message="批注将从这张谱中移除。"
      confirm-label="删除批注"
      @confirm="removeNote"
    />
  </section>
</template>

<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import { api } from '../api'
import { formatWhen } from '../format'
import ConfirmDialog from '../components/ConfirmDialog.vue'
import SheetPage from '../components/SheetPage.vue'

const props = defineProps({
  id: { type: [String, Number], required: true },
})

const router = useRouter()
const tabId = computed(() => Number(props.id))
const tab = ref(null)
const notes = ref([])
const error = ref('')
const noteError = ref('')
const draft = ref('')
const savingNote = ref(false)
const confirmDelete = ref(false)
const confirmNote = ref(false)
const pendingNote = ref(null)
const emptyDocument = { version: 1, header: {}, diagrams: [], systems: [], lyric_sections: [] }

async function load() {
  error.value = ''
  noteError.value = ''
  try {
    const [sheet, sheetNotes] = await Promise.all([
      api.getTab(tabId.value),
      api.listNotes(tabId.value),
    ])
    tab.value = sheet
    notes.value = sheetNotes
  } catch (err) {
    tab.value = null
    notes.value = []
    error.value = err.message || '无法打开这张曲谱。'
  }
}

async function addNote() {
  const content = draft.value.trim()
  if (!content) return
  savingNote.value = true
  noteError.value = ''
  try {
    const note = await api.addNote(tabId.value, content)
    notes.value = [...notes.value, note]
    if (tab.value) tab.value.note_count = notes.value.length
    draft.value = ''
  } catch (err) {
    noteError.value = err.message || '批注保存失败。'
  } finally {
    savingNote.value = false
  }
}

function askDeleteNote(note) {
  pendingNote.value = note
  confirmNote.value = true
}

async function removeNote() {
  const note = pendingNote.value
  pendingNote.value = null
  if (!note) return
  noteError.value = ''
  try {
    await api.deleteNote(note.id)
    notes.value = notes.value.filter((item) => item.id !== note.id)
    if (tab.value) tab.value.note_count = notes.value.length
  } catch (err) {
    noteError.value = err.message || '无法删除这条批注。'
  }
}

async function removeTab() {
  try {
    await api.deleteTab(tabId.value)
    router.push({ name: 'library' })
  } catch (err) {
    error.value = err.message || '无法删除这张曲谱。'
  }
}

onMounted(load)
watch(tabId, load)
</script>
