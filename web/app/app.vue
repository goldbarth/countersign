<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref } from 'vue'
import DictationList from './components/DictationList.vue'
import DictationReview from './components/DictationReview.vue'
import NewDictation from './components/NewDictation.vue'
import {
  errorMessage,
  getDictation,
  listDictations,
  type DictationDetails,
  type DictationSummary,
} from './utils/api'

const POLL_INTERVAL_MS = 2000

const dictations = ref<DictationSummary[]>([])
// Stored by ID, so that a late answer can never appear at another dictation.
const details = ref<Record<string, DictationDetails>>({})
/** Null while a new dictation is entered. */
const selectedId = ref<string | null>(null)
const selected = computed(() => (selectedId.value ? details.value[selectedId.value] : undefined))
const error = ref('')

// Only saves waiting time later. If it fails, the app still works, so a warning is enough.
async function loadModel() {
  try {
    const response = await fetch('/api/model/load', { method: 'POST' })
    if (!response.ok) console.warn('The model could not be loaded:', await response.text())
  } catch (error) {
    console.warn('The API is not reachable:', error)
  }
}

const newestRequest: Record<string, number> = {}

/** Ignores the result, and also an error, if the same thing was requested again meanwhile. */
async function loadNewest<T>(key: string, load: () => Promise<T>, show: (result: T) => void) {
  const request = (newestRequest[key] = (newestRequest[key] ?? 0) + 1)
  try {
    const result = await load()
    if (newestRequest[key] === request) show(result)
  } catch (reason) {
    if (newestRequest[key] === request) throw reason
  }
}

function loadList() {
  return loadNewest('list', listDictations, (result) => (dictations.value = result))
}

function loadDetails(id: string) {
  return loadNewest(
    id,
    () => getDictation(id),
    (result) => (details.value[id] = result),
  )
}

/** Shows an error until the next successful attempt. */
async function attempt(action: () => Promise<void>) {
  try {
    await action()
    error.value = ''
  } catch (reason) {
    error.value = errorMessage(reason)
  }
}

function refresh() {
  return attempt(async () => {
    await loadList()
    const current = dictations.value.find(({ id }) => id === selectedId.value)
    const shown = selected.value
    const outdated =
      current && (shown?.status !== current.status || shown.reviewed_at !== current.reviewed_at)
    if (outdated) await loadDetails(current.id)
  })
}

function select(id: string) {
  selectedId.value = id
  return attempt(() => loadDetails(id))
}

async function onCreated({ id }: DictationSummary) {
  // Do not leave a dictation that was opened while the new one was being sent.
  if (selectedId.value === null) await select(id)
  await refresh()
}

function onReviewed(id: string) {
  return attempt(async () => {
    await Promise.all([loadDetails(id), loadList()])
  })
}

let timer: ReturnType<typeof setTimeout> | undefined
let closed = false

async function poll() {
  await refresh()
  if (!closed) timer = setTimeout(poll, POLL_INTERVAL_MS)
}

onMounted(() => {
  void loadModel()
  void poll()
})
onUnmounted(() => {
  closed = true
  clearTimeout(timer)
})
</script>

<template>
  <div class="app">
    <header class="rail">
      <h1>Countersign</h1>
      <button type="button" class="new" @click="selectedId = null">Neues Diktat</button>
      <DictationList :dictations="dictations" :selected-id="selectedId" @select="select" />
    </header>
    <main>
      <p v-if="error" class="error" role="alert">
        {{ error }} Der nächste Versuch startet automatisch.
      </p>
      <!-- Keeps unsaved decisions, open forms and entered text while another dictation is open. -->
      <KeepAlive>
        <NewDictation v-if="selectedId === null" @created="onCreated" />
        <DictationReview
          v-else-if="selected"
          :key="selected.id"
          :dictation="selected"
          @reviewed="onReviewed"
        />
      </KeepAlive>
      <p v-if="selectedId !== null && !selected" class="loading">Das Diktat wird geladen.</p>
    </main>
  </div>
</template>

<style>
:root {
  color-scheme: light;
  --desk: #dfe6e8;
  --paper: #fff;
  --ink: #1b2b38;
  --ink-soft: #4f616e;
  --line: #a9b8bf;
  --pen: #1d4b9e;
  --marker: #ffe071;
  --marker-edge: #8a6400;
  --sure: #d3e8e4;
  --sure-edge: #2c6f66;
  --stop: #a3262e;
  --read: Charter, 'Bitstream Charter', 'Sitka Text', Cambria, serif;
  --ui: 'Inter Tight', 'Segoe UI', 'Noto Sans', system-ui, sans-serif;
}

*,
*::before,
*::after {
  box-sizing: border-box;
}

body {
  margin: 0;
  background: var(--desk);
  color: var(--ink);
  font: 1rem/1.45 var(--ui);
}

button,
input,
select,
textarea {
  font: inherit;
  color: inherit;
}

button {
  padding: 0.3rem 0.7rem;
  border: 1px solid var(--line);
  border-radius: 4px;
  background: var(--paper);
  cursor: pointer;
}

button:hover:not(:disabled) {
  border-color: var(--pen);
}

button:disabled {
  color: var(--ink-soft);
  background: transparent;
  cursor: not-allowed;
}

button.primary:not(:disabled) {
  border-color: var(--pen);
  background: var(--pen);
  color: #fff;
}

:focus-visible {
  outline: 3px solid var(--pen);
  outline-offset: 2px;
}

h1,
h2,
h3,
p {
  margin: 0;
}

h2 {
  font-size: 1.125rem;
}

.error {
  color: var(--stop);
  font-weight: 600;
}
</style>

<style scoped>
.app {
  display: grid;
  grid-template-columns: 13rem minmax(0, 1fr);
  height: 100vh;
}

.rail {
  display: flex;
  flex-direction: column;
  gap: 1rem;
  padding: 1.25rem 1rem;
  overflow-y: auto;
}

h1 {
  font: 600 1.375rem/1.2 var(--read);
}

main {
  display: flex;
  flex-direction: column;
  min-height: 0;
}

main > .error,
.loading {
  padding: 1rem 1.25rem;
}

@media (max-width: 60rem) {
  .app {
    display: block;
    height: auto;
  }

  .rail {
    max-height: 16rem;
  }
}
</style>
