<script setup lang="ts">
import { computed, useId } from 'vue'
import type { Entry, Review, Suggestion } from '../utils/api'
import {
  describeEntry,
  describeProblem,
  formatConfidence,
  needsAttention,
  TYPE_LABELS,
} from '../utils/suggestions'
import EntryForm from './EntryForm.vue'

const props = defineProps<{
  suggestion: Suggestion
  review: Review | undefined
  active: boolean
  editing: boolean
  /** The decision is saved, so there are no buttons. */
  reviewed: boolean
  /** The decision is being saved. */
  locked: boolean
}>()
const emit = defineEmits<{
  decide: [review: Review]
  edit: []
  cancel: []
}>()

const DECISION_LABELS = { accepted: 'Angenommen', changed: 'Geändert', rejected: 'Verworfen' }

const titleId = useId()
const entry = computed(() => props.review?.entry ?? props.suggestion.entry)
const unsupported = computed(() => props.suggestion.fact_check.status === 'unsupported')

function inOneLine(entry: Entry) {
  const fields = describeEntry(entry).map(([label, value]) => `${label}: ${value}`)
  return [`${TYPE_LABELS[entry.resource_type]} ${entry.name}`, ...fields].join(', ')
}

function decide(decision: 'accepted' | 'rejected') {
  emit('decide', { decision, entry: null })
}
</script>

<template>
  <li
    :class="['suggestion', { compact: !needsAttention(suggestion), active }, review?.decision]"
    :aria-current="active ? 'true' : undefined"
    :aria-labelledby="titleId"
  >
    <h3 :id="titleId">
      <span class="type">{{ TYPE_LABELS[entry.resource_type] }}</span>
      {{ ' ' }}<span class="name">{{ entry.name }}</span>
    </h3>
    <dl>
      <div v-for="[label, value] in describeEntry(entry)" :key="label">
        <dt>{{ label }}</dt>
        <dd>{{ value }}</dd>
      </div>
    </dl>
    <p v-if="review?.entry" class="original">Vorschlag war: {{ inOneLine(suggestion.entry) }}</p>

    <div class="trust">
      <p v-if="unsupported" class="unsupported">Nicht belegt</p>
      <p>Konfidenz {{ formatConfidence(suggestion.confidence) }}</p>
      <ul v-if="suggestion.fact_check.problems.length > 0">
        <li v-for="problem in suggestion.fact_check.problems" :key="problem">
          {{ describeProblem(problem) }}
        </li>
      </ul>
    </div>
    <blockquote v-if="needsAttention(suggestion)">{{ suggestion.evidence }}</blockquote>

    <p v-if="reviewed && review" class="decision">{{ DECISION_LABELS[review.decision] }}</p>
    <EntryForm
      v-else-if="editing && !reviewed"
      :entry="entry"
      :original="suggestion.entry"
      @apply="$emit('decide', { decision: 'changed', entry: $event })"
      @cancel="$emit('cancel')"
    />
    <div v-else-if="!reviewed" class="actions">
      <button
        type="button"
        :aria-pressed="review?.decision === 'accepted'"
        :disabled="locked"
        @click="decide('accepted')"
      >
        Annehmen
      </button>
      <button
        type="button"
        :aria-pressed="review?.decision === 'changed'"
        :disabled="locked"
        @click="$emit('edit')"
      >
        Ändern
      </button>
      <button
        type="button"
        :aria-pressed="review?.decision === 'rejected'"
        :disabled="locked"
        @click="decide('rejected')"
      >
        Verwerfen
      </button>
    </div>
  </li>
</template>

<style scoped>
.suggestion {
  padding: 0.9rem 1rem;
  border-left: 6px solid var(--marker);
  background: var(--bg);
  cursor: pointer;
}

.suggestion.active {
  outline: 3px solid var(--accent);
  outline-offset: 0;
}

.suggestion.compact {
  display: flex;
  flex-wrap: wrap;
  gap: 0.25rem 1rem;
  align-items: baseline;
  padding: 0.45rem 0.75rem;
  border-left-color: var(--sure-edge);
}

h3 {
  font: 500 1.1875rem/1.3 var(--font-sans);
}

.compact h3 {
  font-size: 1rem;
}

.type {
  color: var(--text-tertiary);
  font: 0.875rem var(--font-mono);
}

.rejected .name {
  text-decoration: line-through;
}

dl {
  display: flex;
  flex-wrap: wrap;
  gap: 0.1rem 1rem;
  margin: 0.25rem 0;
}

.compact dl {
  margin: 0;
}

dl div {
  display: flex;
  gap: 0.35rem;
}

dt {
  color: var(--text-tertiary);
}

dd {
  margin: 0;
  font-weight: 500;
}

.trust {
  display: flex;
  flex-wrap: wrap;
  gap: 0 1rem;
  font-size: 0.875rem;
}

.trust ul {
  flex-basis: 100%;
  margin: 0;
  padding-left: 1.1rem;
}

.unsupported {
  color: var(--text);
  font-weight: 500;
}

.original {
  color: var(--text-tertiary);
  font-size: 0.875rem;
}

blockquote {
  margin: 0.5rem 0 0;
  font-family: var(--font-sans);
  white-space: pre-wrap;
  overflow-wrap: anywhere;
}

blockquote::before {
  content: '„';
}

blockquote::after {
  content: '“';
}

.actions {
  display: flex;
  flex-wrap: wrap;
  gap: 0.4rem;
  margin-top: 0.75rem;
  cursor: default;
}

.compact .actions {
  margin: 0 0 0 auto;
}

.compact form,
.compact .original {
  flex-basis: 100%;
}

.actions [aria-pressed='true'] {
  border-color: var(--project-surface);
  background: var(--project-surface);
  color: var(--project-text);
}

.actions [aria-pressed='true']::before {
  content: '✓ ';
}

.decision {
  font-weight: 500;
}

/* Below the dictation, which stays at the top there (DictationReview.vue). */
@media (max-width: 60rem) {
  .suggestion {
    scroll-margin-top: 42vh;
  }
}
</style>
