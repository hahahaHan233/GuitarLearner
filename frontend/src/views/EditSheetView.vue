<template>
  <section>
    <div class="view-header">
      <div>
        <h1>{{ isEdit ? '修订曲谱' : '新增曲谱' }}</h1>
        <p class="lede">
          {{ isEdit ? '可修改曲目信息、谱面文本或结构化数据。' : '可粘贴 ASCII 六线谱、编辑 JSON，或导入 Guitar Pro 3–5、MusicXML、ChordPro，以及本应用的曲谱文件。导入后会排成标准六线谱。' }}
        </p>
      </div>
    </div>

    <p v-if="error" class="banner error">{{ error }}</p>
    <p v-else-if="loading" class="hint">正在载入曲谱…</p>

    <form v-else class="form-card" @submit.prevent="save">
      <div class="form-grid">
        <label>
          曲名
          <input v-model="form.title" type="text" required maxlength="200" />
        </label>
        <label>
          艺人
          <input v-model="form.artist" type="text" required maxlength="200" placeholder="演奏者、教材，或你自己的名字" />
        </label>
        <label>
          调性
          <input v-model="form.key" type="text" required maxlength="40" placeholder="如 A minor、E小调" />
        </label>
        <label>
          演奏调
          <input v-model="form.play" type="text" maxlength="40" placeholder="与调性相同，移调时再另填" />
        </label>
        <label>
          变调夹（品位，0 表示不用）
          <input v-model.number="form.capo" type="number" min="0" max="12" required />
        </label>
        <label>
          调弦
          <input v-model="form.tuning" type="text" required maxlength="80" />
        </label>
        <label class="full">
          标签
          <input v-model="tagText" type="text" placeholder="练习, 分解, A小调" />
          <span class="hint">用逗号分隔，可选。</span>
        </label>
        <div class="full">
          <div class="inline-actions" style="margin-bottom: 0.45rem">
            <span class="field-label" style="margin: 0">谱面文本</span>
            <label class="btn file-btn" style="text-transform: none; letter-spacing: 0; font-size: 0.9rem">
              {{ importing ? '导入中…' : '导入文件' }}
              <input
                type="file"
                accept=".txt,.md,.json,.gp3,.gp4,.gp5,.gpx,.musicxml,.xml,.mxl,.cho,.chopro,.crd,.pro,text/plain,text/markdown,application/json,application/xml,text/xml"
                :disabled="importing"
                @change="onFile"
              />
            </label>
            <button type="button" @click="parseNow" :disabled="parsing || !form.content">
              {{ parsing ? '解析中…' : '解析为六线谱' }}
            </button>
            <span class="hint">{{ lineCount }} 行 · 支持 .txt .md .json .gp3 .gp4 .gp5 .gpx .musicxml .mxl .cho</span>
          </div>
          <div v-if="importInfo" class="import-status" data-testid="import-status">
            <p class="import-type">
              识别为：{{ importInfo.format_label }}<template v-if="importInfo.filename"> · {{ importInfo.filename }}</template>
            </p>
            <p v-if="importInfo.track_name" class="hint">
              使用音轨「{{ importInfo.track_name }}」<template v-if="importInfo.tracks.length > 1">
                （文件中共 {{ importInfo.tracks.length }} 条音轨：{{ importInfo.tracks.join('、') }}）</template>。
            </p>
            <p v-for="(warning, index) in importInfo.warnings" :key="'w'+index" class="hint">{{ warning }}</p>
            <p v-for="(item, index) in importInfo.dropped" :key="'d'+index" class="hint muted">{{ item }}</p>
          </div>
          <textarea
            id="content"
            v-model="form.content"
            class="content-input"
            spellcheck="false"
            placeholder="在此粘贴六线 ASCII 谱，空格会保留。点「解析为六线谱」即可排版。"
          ></textarea>
        </div>
        <details class="full document-details">
          <summary>结构化曲谱（JSON）</summary>
          <span class="hint">谱面按这份数据绘制。解析文本后会自动更新，也可以直接改。</span>
          <textarea
            v-model="documentText"
            class="content-input document-input"
            spellcheck="false"
            @input="onDocumentTyped"
          ></textarea>
        </details>
      </div>
      <div class="form-actions">
        <button type="submit" class="primary" :disabled="saving">{{ saving ? '保存中…' : (isEdit ? '保存修改' : '保存曲谱') }}</button>
        <button type="button" class="ghost" @click="cancel">取消</button>
      </div>
    </form>

    <div v-if="previewDocument && !loading" class="preview-block">
      <h2 class="preview-heading">谱面预览</h2>
      <SheetPage
        :document="previewDocument"
        :title="form.title"
        :artist="form.artist"
        :song-key="form.key"
        :play="form.play"
        :capo="Number(form.capo) || 0"
        :fallback-content="form.content"
      />
    </div>
  </section>
</template>

<script setup>
import { computed, onMounted, reactive, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import { api } from '../api'
import SheetPage from '../components/SheetPage.vue'

const props = defineProps({
  id: { type: [String, Number], default: null },
})

const router = useRouter()
const isEdit = computed(() => Boolean(props.id))
const loading = ref(false)
const saving = ref(false)
const parsing = ref(false)
const importing = ref(false)
const importInfo = ref(null)
const error = ref('')
const tagText = ref('')
const documentText = ref('')
const documentDirty = ref(false)
const previewDocument = ref(null)
const form = reactive({
  title: '',
  artist: '',
  key: '',
  play: '',
  capo: 0,
  tuning: 'E A D G B E',
  content: '',
})

const lineCount = computed(() => {
  if (!form.content) return 0
  return form.content.split(/\r\n|\r|\n/).length
})

function tagsFromText(value) {
  return value
    .split(',')
    .map((part) => part.trim())
    .filter(Boolean)
}

function pretty(document) {
  return JSON.stringify(document || {}, null, 2)
}

function parseDocumentText() {
  try {
    const value = JSON.parse(documentText.value || '{}')
    error.value = error.value && error.value.startsWith('JSON') ? '' : error.value
    return value
  } catch {
    return null
  }
}

function applySheet(sheet) {
  form.title = sheet.title
  form.artist = sheet.artist
  form.key = sheet.key
  form.play = sheet.play || sheet.key
  form.capo = sheet.capo
  form.tuning = sheet.tuning
  form.content = sheet.content
  tagText.value = (sheet.tags || []).join(', ')
  previewDocument.value = sheet.document || null
  documentText.value = pretty(sheet.document || {})
  documentDirty.value = false
}

function resetBlank() {
  form.title = ''
  form.artist = ''
  form.key = ''
  form.play = ''
  form.capo = 0
  form.tuning = 'E A D G B E'
  form.content = ''
  tagText.value = ''
  documentText.value = pretty({
    version: 1,
    header: {},
    diagrams: [],
    systems: [],
    lyric_sections: [],
  })
  previewDocument.value = null
  documentDirty.value = false
  importInfo.value = null
}

async function load() {
  error.value = ''
  if (!isEdit.value) {
    resetBlank()
    return
  }
  loading.value = true
  try {
    applySheet(await api.getTab(props.id))
  } catch (err) {
    error.value = err.message || '无法载入这张曲谱。'
  } finally {
    loading.value = false
  }
}

function applyImport(result) {
  const header = (result.document && result.document.header) || {}
  if (header.title) form.title = header.title
  else if (!form.title.trim() && result.filename) {
    form.title = result.filename.replace(/\.[^.]+$/, '')
  }
  if (header.artist) form.artist = header.artist
  if (header.key) form.key = header.key
  if (header.play || header.key) form.play = header.play || header.key
  if (typeof header.capo === 'number') form.capo = header.capo
  if (header.tuning) form.tuning = header.tuning
  form.content = result.content || form.content
  previewDocument.value = result.document || null
  documentText.value = pretty(result.document || {})
  documentDirty.value = false
  importInfo.value = {
    format: result.format,
    format_label: result.format_label,
    filename: result.filename || '',
    warnings: result.warnings || [],
    dropped: result.dropped || [],
    tracks: result.tracks || [],
    track_name: result.track_name || '',
  }
}

async function onFile(event) {
  const file = event.target.files && event.target.files[0]
  event.target.value = ''
  if (!file) return
  importing.value = true
  error.value = ''
  try {
    const result = await api.importFile(file, {
      title: form.title,
      artist: form.artist,
      key: form.key,
      play: form.play,
      capo: form.capo,
      tuning: form.tuning,
    })
    applyImport(result)
  } catch (err) {
    error.value = err.message || '无法导入这个文件。'
    importInfo.value = null
  } finally {
    importing.value = false
  }
}

function onDocumentTyped() {
  documentDirty.value = true
  const parsed = parseDocumentText()
  if (parsed) {
    previewDocument.value = parsed
    if (error.value.startsWith('JSON')) error.value = ''
  } else {
    error.value = 'JSON 格式有误，修正后会更新预览。'
  }
}

async function parseNow() {
  if (!form.content.trim()) return
  parsing.value = true
  error.value = ''
  try {
    const result = await api.parseTab({
      title: form.title,
      artist: form.artist,
      key: form.key,
      play: form.play || form.key,
      capo: Number(form.capo) || 0,
      tuning: form.tuning,
      content: form.content,
    })
    previewDocument.value = result.document
    documentText.value = pretty(result.document)
    documentDirty.value = false
  } catch (err) {
    error.value = err.message || '无法解析这段谱面文本。'
  } finally {
    parsing.value = false
  }
}

function currentDocument() {
  const parsed = parseDocumentText()
  if (parsed) return parsed
  return previewDocument.value
}

async function save() {
  saving.value = true
  error.value = ''
  const document = currentDocument()
  if (documentText.value.trim() && !parseDocumentText()) {
    error.value = 'JSON 格式有误，曲谱未保存。'
    saving.value = false
    return
  }
  const hasDocument = document && ((document.systems || []).length || (document.lyric_sections || []).length || (document.diagrams || []).length)
  if (!form.content.trim() && !hasDocument) {
    error.value = '请先填写谱面文本、导入文件，或提供结构化曲谱，再保存。'
    saving.value = false
    return
  }
  const payload = {
    title: form.title,
    artist: form.artist,
    key: form.key,
    play: form.play || form.key,
    capo: Number(form.capo) || 0,
    tuning: form.tuning,
    tags: tagsFromText(tagText.value),
    content: form.content,
    document,
  }
  try {
    const saved = isEdit.value
      ? await api.updateTab(props.id, payload)
      : await api.createTab(payload)
    router.push({ name: 'sheet', params: { id: saved.id } })
  } catch (err) {
    error.value = err.message || '曲谱保存失败。'
  } finally {
    saving.value = false
  }
}

function cancel() {
  if (isEdit.value) {
    router.push({ name: 'sheet', params: { id: props.id } })
  } else {
    router.push({ name: 'library' })
  }
}

onMounted(load)
watch(() => props.id, load)
</script>
