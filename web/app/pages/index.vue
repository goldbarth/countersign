<script setup lang="ts">
import { useDictation } from '../composables/useDictation.ts'

const { dictations, error } = useDictation()
</script>

<template>
  <main class="dictations-page">
    <p v-if="error" class="error" role="alert">
      {{ error }} Der nächste Versuch startet automatisch.
    </p>
    <DictationList :dictations="dictations" />
  </main>
</template>

<style scoped>
.dictations-page {
  width: 100%;
  max-width: 64rem;
  margin-inline: auto;
  padding: var(--space-6) var(--space-5);
}
</style>
