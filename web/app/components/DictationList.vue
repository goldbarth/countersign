<script setup lang="ts">
import type { DictationSummary } from '../utils/api'
import { computed } from 'vue'
import DictationRow from './DictationRow.vue'

const props = defineProps<{ dictations: DictationSummary[] }>()
const newestFirst = computed(() =>
  props.dictations.toSorted((a, b) => Date.parse(b.created_at) - Date.parse(a.created_at)),
)
const countersigned = computed(() =>
  newestFirst.value.filter((dictation) => dictation.reviewed_at !== null),
)
const readyForReview = computed(() =>
  newestFirst.value.filter(
    (dictation) => dictation.status === 'ready' && dictation.reviewed_at === null,
  ),
)
const inProgress = computed(() =>
  newestFirst.value.filter(
    (dictation) =>
      dictation.reviewed_at === null &&
      (dictation.status === 'waiting' ||
        dictation.status === 'running' ||
        dictation.status === 'failed'),
  ),
)
</script>

<template>
  <nav aria-label="Diktate">
    <section v-if="readyForReview.length > 0" aria-labelledby="ready-title">
      <h3 class="ready-heading">
        <span id="ready-title">Zu prüfen</span>
        <span class="group-count">{{ readyForReview.length }}</span>
      </h3>
      <ul>
        <DictationRow
          v-for="dictation in readyForReview"
          :key="dictation.id"
          :dictation="dictation"
        />
      </ul>
    </section>
    <section v-if="inProgress.length > 0" aria-labelledby="in-progress-title">
      <h3>
        <span id="in-progress-title">In Arbeit</span>
        <span class="group-count">{{ inProgress.length }}</span>
      </h3>
      <ul>
        <DictationRow v-for="dictation in inProgress" :key="dictation.id" :dictation="dictation" />
      </ul>
    </section>
    <section v-if="countersigned.length > 0" aria-labelledby="countersigned-title">
      <h3>
        <span id="countersigned-title">Gegengezeichnet</span>
        <span class="group-count">{{ countersigned.length }}</span>
      </h3>
      <ul>
        <DictationRow
          v-for="dictation in countersigned"
          :key="dictation.id"
          :dictation="dictation"
        />
      </ul>
    </section>
  </nav>
</template>

<style scoped>
section + section {
  margin-block-start: 40px;
}

section h3 {
  padding-block-end: var(--space-2);
  margin-block-end: var(--space-2);
  border-block-end: 1px solid var(--line);
  font: 500 18px/1.3 var(--font-sans);
}

section .ready-heading {
  border-block-end: 2px solid var(--marker-edge);
}

.ready-heading + ul {
  display: grid;
  gap: var(--space-2);
}

.group-count {
  font: var(--text-meta);
  color: var(--text-tertiary);
  margin-inline-start: var(--space-2);
}

ul {
  margin: 0;
  padding: 0;
  list-style: none;
}
</style>
