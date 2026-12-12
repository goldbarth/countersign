<script setup lang="ts">
import { useDictation } from '../composables/useDictation.ts'

const { dictations, error } = useDictation()
</script>

<template>
  <main>
    <button type="button" class="primary" @click="navigateTo('/neu')">
      <span class="new-dictation-icon" aria-hidden="true"></span>
      Neues Diktat
    </button>
    <p v-if="error" class="error" role="alert">
      {{ error }} Der nächste Versuch startet automatisch.
    </p>
    <DictationList
      :dictations="dictations"
      :selected-id="null"
      @select="(id) => navigateTo(`/diktate/${id}`)"
    />
  </main>
</template>

<style scoped>
.new-dictation-icon::before {
  content: '+';
  margin-inline-end: var(--space-1);
}
</style>
