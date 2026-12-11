<script setup lang="ts">
import { computed, useTemplateRef } from 'vue'
import type { Suggestion } from '../utils/api'
import { splitByEvidence } from '../utils/evidence'
import { needsAttention } from '../utils/suggestions'

const props = defineProps<{ text: string; suggestions: Suggestion[]; activeId: string | null }>()

const segments = computed(() =>
  splitByEvidence(props.text, props.suggestions).map(({ text, suggestions }) => ({
    text,
    marked: suggestions.length > 0,
    attention: suggestions.some(needsAttention),
    active: suggestions.some(({ id }) => id === props.activeId),
  })),
)
const notFound = computed(
  () => props.activeId !== null && !segments.value.some(({ active }) => active),
)

const root = useTemplateRef('root')

function jumpToActive() {
  root.value?.querySelector('mark.active')?.scrollIntoView({ block: 'center' })
}

defineExpose({ jumpToActive })
</script>

<template>
  <div ref="root">
    <p class="not-found" role="status">
      {{ notFound ? 'Zu diesem Vorschlag gibt es keine Textstelle im Diktat.' : '' }}
    </p>
    <p class="dictation-text">
      <template v-for="(segment, index) in segments" :key="index">
        <mark
          v-if="segment.marked"
          :class="{ attention: segment.attention, active: segment.active }"
          v-text="segment.text"
        ></mark>
        <template v-else>{{ segment.text }}</template>
      </template>
    </p>
  </div>
</template>

<style scoped>
.dictation-text {
  max-width: 70ch;
  font: 1.125rem/1.7 var(--font-sans);
  white-space: pre-wrap;
  overflow-wrap: anywhere;
}

.not-found {
  position: sticky;
  top: 0;
  background: var(--bg);
  color: var(--text);
  font-weight: 500;
}

.not-found:not(:empty) {
  padding-block: 0.5rem;
}

/* The line style also shows the difference without color. */
mark {
  border-bottom: 2px dotted var(--sure-edge);
  background: var(--sure);
  color: inherit;
}

mark.attention {
  border-bottom: 2px solid var(--marker-edge);
  background: var(--marker);
}

mark.active {
  outline: 3px solid var(--accent);
}
</style>
