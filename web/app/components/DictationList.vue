<script setup lang="ts">
import type { DictationSummary } from '../utils/api'
import { computed } from 'vue'

const props = defineProps<{ dictations: DictationSummary[] }>()
const countersigned = computed(() =>
  props.dictations.filter((dictation) => dictation.reviewed_at !== null),
)
const readyForReview = computed(() =>
  props.dictations.filter(
    (dictation) => dictation.status === 'ready' && dictation.reviewed_at === null,
  ),
)
const inProgress = computed(() =>
  props.dictations.filter(
    (dictation) =>
      dictation.reviewed_at === null &&
      (dictation.status === 'waiting' ||
        dictation.status === 'running' ||
        dictation.status === 'failed'),
  ),
)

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
    <section aria-labelledby="ready-title">
      <h2>
        <span id="ready-title">Zu prüfen</span>
        <span class="group-count">{{ readyForReview.length }}</span>
      </h2>
      <ul>
        <li v-for="dictation in readyForReview" :key="dictation.id">
          <span class="time">{{ formatTime(dictation.created_at) }}</span>
          <span v-if="dictation.is_test" class="test-tag">Testdiktat</span>
          <span :class="['status', { open: status(dictation) === 'bereit' }]">
            {{ status(dictation) }}
          </span>
          <NuxtLink :to="`/diktate/${dictation.id}`" class="link-text">Prüfen →</NuxtLink>
        </li>
      </ul>
    </section>
    <section aria-labelledby="in-progress-title">
      <h2>
        <span id="in-progress-title">In Arbeit</span>
        <span class="group-count">{{ inProgress.length }}</span>
      </h2>
      <ul>
        <li v-for="dictation in inProgress" :key="dictation.id">
          <span class="time">{{ formatTime(dictation.created_at) }}</span>
          <span v-if="dictation.is_test" class="test-tag">Testdiktat</span>
          <span :class="['status', { open: status(dictation) === 'bereit' }]">
            {{ status(dictation) }}
          </span>
          <NuxtLink :to="`/diktate/${dictation.id}`" class="link-text">
            {{ dictation.status === 'failed' ? 'Ansehen →' : 'Lesen →' }}
          </NuxtLink>
        </li>
      </ul>
    </section>
    <section aria-labelledby="countersigned-title">
      <h2>
        <span id="countersigned-title">Gegengezeichnet</span>
        <span class="group-count">{{ countersigned.length }}</span>
      </h2>
      <ul>
        <li v-for="dictation in countersigned" :key="dictation.id">
          <span class="time">{{ formatTime(dictation.created_at) }}</span>
          <span v-if="dictation.is_test" class="test-tag">Testdiktat</span>
          <span :class="['status', { open: status(dictation) === 'bereit' }]">
            {{ status(dictation) }}
          </span>
          <NuxtLink :to="`/diktate/${dictation.id}`" class="link-text">Ansehen →</NuxtLink>
        </li>
      </ul>
    </section>
  </nav>
</template>

<style scoped>
section + section {
  margin-block-start: var(--space-6);
}

section h2 {
  padding-block-end: var(--space-1);
  margin-block-end: var(--space-2);
  border-block-end: 1px solid var(--line);
  font-size: 1rem;
  font-weight: 500;
}

.group-count {
  font: var(--text-meta);
  font-size: 0.6875rem;
  color: var(--text-tertiary);
  margin-inline-start: var(--space-2);
}

.link-text {
  font: var(--text-link);
  color: var(--accent);
  text-decoration: none;
  white-space: nowrap;
  margin-inline-start: auto;
}

.link-text:hover {
  color: var(--accent-hover);
}

.test-tag {
  font: var(--text-meta);
  color: var(--tag-text);
  background: var(--tag-fill);
  border: 1px solid var(--tag-border);
  border-radius: var(--radius-sm);
  padding-inline: var(--space-1);
}

ul {
  display: grid;
  gap: 0.25rem;
  margin: 0;
  padding: 0;
  list-style: none;
}

li {
  display: flex;
  align-items: center;
  gap: var(--space-2);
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
