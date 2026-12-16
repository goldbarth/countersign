<script setup lang="ts">
import wordmark from '../../../docs/assets/wordmark/countersign-wordmark-on-light.svg'
</script>

<template>
  <div class="page-frame">
    <div class="notice-bar">
      <span
        >Synthetische Daten · nicht für den klinischen Einsatz · keine echten Patientendaten
        eingeben</span
      >
      <span>qwen3.8:27b · lokal über Ollama</span>
    </div>

    <header class="site-header">
      <h1>
        <span class="visually-hidden">Countersign</span>
        <img :src="wordmark" alt="Countersign" aria-hidden="true" />
      </h1>
      <slot name="actions" />
    </header>

    <slot />
  </div>
</template>

<style scoped>
.page-frame {
  display: grid;
  grid-template-rows: auto auto minmax(0, 1fr);
  height: 100dvh;
}

.notice-bar,
.site-header {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: var(--space-2);
  padding-inline: var(--space-6);
}

.notice-bar {
  padding-block: var(--space-1);
  background: var(--project-surface);
  color: var(--project-text);
  font: 0.75rem/1.4 var(--font-mono);
}

.site-header {
  padding-block: var(--space-3);
  background: var(--bg);
  border-bottom: 1px solid var(--line);
}

.site-header img {
  display: block;
  width: auto;
  height: 1.25rem;
}

.visually-hidden {
  position: absolute;
  width: 1px;
  height: 1px;
  overflow: hidden;
  clip-path: inset(50%);
  white-space: nowrap;
}

@media (max-width: 60rem) {
  .page-frame {
    height: auto;
    min-height: 100dvh;
    grid-template-rows: auto auto 1fr;
  }
}
</style>
