<script setup lang="ts">
import { ref } from 'vue'
import { createDictation, errorMessage, type DictationSummary } from '../utils/api'

const emit = defineEmits<{ created: [dictation: DictationSummary] }>()

const text = ref('')
const sending = ref(false)
const error = ref('')

async function send() {
  if (sending.value) return
  error.value = ''
  if (!text.value.trim()) {
    error.value = 'Das Diktat ist leer.'
    return
  }

  sending.value = true
  try {
    const created = await createDictation(text.value)
    text.value = ''
    emit('created', created)
  } catch (reason) {
    error.value = errorMessage(reason)
  } finally {
    sending.value = false
  }
}
</script>

<template>
  <form class="new-dictation" @submit.prevent="send">
    <h2><label for="dictation-text">Neues Diktat</label></h2>
    <p id="dictation-hint">Nur erfundene Texte eingeben, keine echten Patientendaten.</p>
    <!-- Read-only while sending, because text added then would be lost. -->
    <textarea
      id="dictation-text"
      v-model="text"
      rows="14"
      aria-describedby="dictation-hint"
      :readonly="sending"
    ></textarea>
    <p v-if="error" class="error" role="alert">{{ error }}</p>
    <button type="submit" class="primary" :disabled="sending">Diktat senden</button>
  </form>
</template>

<style scoped>
.new-dictation {
  display: grid;
  gap: 0.75rem;
  justify-items: start;
  max-width: 46rem;
  padding: 1.25rem;
}

textarea {
  width: 100%;
  padding: 1rem;
  border: 1px solid var(--line);
  border-radius: 2px;
  background: var(--bg);
  font: 1.125rem/1.6 var(--font-sans);
}
</style>
