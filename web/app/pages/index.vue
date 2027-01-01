<script setup lang="ts">
import { useDictation } from '../composables/useDictation.ts'

const { dictations, error } = useDictation()
</script>

<template>
  <main class="dictations-page">
    <h2 class="page-title">Diktate</h2>
    <p class="intro">Neueste zuerst. Ein Diktat lässt sich lesen, sobald es gesendet ist.</p>
    <p v-if="error" class="error" role="alert">
      {{ error }} Der nächste Versuch startet automatisch.
    </p>
    <DictationList :dictations="dictations" />
  </main>
</template>

<style scoped>
.page-title {
  margin: 0 0 var(--space-2);
  font: var(--text-heading);
}

.intro {
  margin: 0 0 var(--space-6);
  font: var(--text-description);
  color: var(--text-secondary);
}

.dictations-page {
  width: 100%;
  max-width: var(--w-wide);
  margin-inline: auto;
  padding: var(--space-6) var(--space-5);
}

@media (width < 620px) {
  .dictations-page {
    padding-inline: var(--space-4);
  }
}
</style>
