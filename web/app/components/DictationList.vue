<script setup lang="ts">
import type { DictationSummary } from '../utils/api'

defineProps<{ dictations: DictationSummary[]; selectedId: string | null }>()
defineEmits<{ select: [id: string] }>()

const STATUS_LABELS = {
  waiting: 'wartend',
  running: 'läuft',
  ready: 'bereit',
  failed: 'fehlgeschlagen',
}

function status(dictation: DictationSummary) {
  return dictation.reviewed_at ? 'geprüft' : STATUS_LABELS[dictation.status]
}

function formatTime(time: string) {
  return new Date(time).toLocaleString('de-DE', { dateStyle: 'short', timeStyle: 'short' })
}
</script>

<template>
  <nav aria-label="Diktate">
    <ul>
      <li v-for="dictation in dictations" :key="dictation.id">
        <button
          type="button"
          :aria-current="dictation.id === selectedId ? 'true' : undefined"
          @click="$emit('select', dictation.id)"
        >
          <span class="time">{{ formatTime(dictation.created_at) }}</span>
          <span v-if="dictation.is_test">Testdiktat</span>
          <span :class="['status', { open: status(dictation) === 'bereit' }]">
            {{ status(dictation) }}
          </span>
        </button>
      </li>
    </ul>
  </nav>
</template>

<style scoped>
ul {
  display: grid;
  gap: 0.25rem;
  margin: 0;
  padding: 0;
  list-style: none;
}

button {
  display: grid;
  width: 100%;
  border-color: transparent;
  background: transparent;
  text-align: left;
}

button[aria-current] {
  border-color: var(--accent);
  background: var(--bg);
}

.time {
  font-variant-numeric: tabular-nums;
}

.status {
  color: var(--text-secondary);
  font-size: 0.875rem;
}

.status.open {
  color: var(--accent);
  font-weight: 500;
}
</style>
