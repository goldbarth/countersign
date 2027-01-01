<script setup lang="ts">
import type { DictationSummary } from '../utils/api'
import { computed } from 'vue'
import StatusDot, { type DotState } from './StatusDot.vue'

const props = defineProps<{ dictation: DictationSummary }>()

interface Status {
  state: DotState
  label: string
  note?: string
}

function statusOf(dictation: DictationSummary): Status {
  if (dictation.reviewed_at) return { state: 'concluded', label: 'gegengezeichnet' }

  switch (dictation.status) {
    case 'ready': {
      const count = dictation.suggestion_count
      const noun = count === 1 ? 'Vorschlag' : 'Vorschläge'
      return {
        state: 'active',
        label: 'bereit zur Prüfung',
        note: `${count} ${noun} · ${dictation.close_review_count} genau prüfen`,
      }
    }
    case 'running':
      return { state: 'running', label: 'Extraktion läuft' }
    case 'waiting': {
      const position = dictation.queue_position
      return { state: 'open', label: position ? `wartet · Platz ${position}` : 'wartet' }
    }
    case 'failed':
      return { state: 'paused', label: 'fehlgeschlagen', note: 'neu senden für neuen Versuch' }
  }
}

const status = computed(() => statusOf(props.dictation))

const linkLabel = computed(() => {
  if (props.dictation.reviewed_at || props.dictation.status === 'failed') return 'Ansehen →'
  return props.dictation.status === 'ready' ? 'Prüfen →' : 'Lesen →'
})

function formatTime(time: string) {
  return new Date(time).toLocaleString('de-DE', { dateStyle: 'short', timeStyle: 'short' })
}
</script>

<template>
  <li>
    <NuxtLink
      :to="`/diktate/${dictation.id}`"
      :class="['row', { card: status.state === 'active', reviewed: status.state === 'concluded' }]"
    >
      <span class="time">{{ formatTime(dictation.created_at) }}</span>
      <span class="preview">
        <span v-if="dictation.is_test" class="test-tag">Testdiktat</span>
        {{ dictation.text_preview }}
      </span>
      <span class="status">
        <StatusDot :state="status.state" :label="status.label" />
        <span v-if="status.note" class="note">{{ status.note }}</span>
      </span>
      <span class="link-text">{{ linkLabel }}</span>
    </NuxtLink>
  </li>
</template>

<style scoped>
.row {
  display: grid;
  grid-template-columns: 8.5rem minmax(0, 1fr) 14rem 5rem;
  align-items: center;
  gap: var(--space-4);
  padding: 14px var(--space-4);
  border-block-end: 1px solid var(--line-soft);
  color: inherit;
  text-decoration: none;
}

.card {
  padding: var(--space-4);
  border: 1px solid var(--line);
  border-radius: var(--radius);
  background: var(--bg);
}

.reviewed {
  color: var(--text-secondary);
}

.time {
  font: var(--text-numbers);
  font-variant-numeric: tabular-nums;
}

.preview {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.test-tag {
  font: var(--text-meta);
  color: var(--tag-text);
  background: var(--tag-fill);
  border: 1px solid var(--tag-border);
  border-radius: var(--radius-sm);
  padding-inline: var(--space-1);
}

.status {
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.note {
  font: var(--text-meta);
  color: var(--text-secondary);
}

.link-text {
  font: var(--text-link);
  color: var(--accent);
  text-align: end;
  white-space: nowrap;
}

.row:hover .link-text {
  color: var(--accent-hover);
}

@media (width < 620px) {
  .row {
    grid-template-columns: auto minmax(0, 1fr);
    gap: var(--space-2) var(--space-4);
  }

  .time {
    align-self: start;
  }

  .status {
    grid-area: 1 / 2;
    align-items: end;
    text-align: end;
  }

  .preview,
  .link-text {
    grid-column: 1 / -1;
  }
}

@media (width < 360px) {
  .row {
    column-gap: var(--space-2);
  }

  .time {
    font-size: 12px;
  }
}
</style>
