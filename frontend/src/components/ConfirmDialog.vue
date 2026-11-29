<template>
  <div
    v-if="open"
    class="dialog-backdrop"
    role="presentation"
    @click.self="close"
  >
    <div class="dialog" role="dialog" aria-modal="true" :aria-labelledby="titleId">
      <h2 :id="titleId">{{ title }}</h2>
      <p>{{ message }}</p>
      <div class="inline-actions">
        <button type="button" class="ghost" @click="close">取消</button>
        <button type="button" :class="danger ? 'danger' : 'primary'" @click="confirm">
          {{ confirmLabel }}
        </button>
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed } from 'vue'

const open = defineModel('open', { type: Boolean, default: false })
const props = defineProps({
  title: { type: String, default: '请确认' },
  message: { type: String, default: '' },
  confirmLabel: { type: String, default: '删除' },
  danger: { type: Boolean, default: true },
})
const emit = defineEmits(['confirm'])

const titleId = computed(() => 'confirm-title')

function close() {
  open.value = false
}

function confirm() {
  emit('confirm')
  open.value = false
}
</script>
