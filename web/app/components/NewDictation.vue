<script setup lang="ts">
import { ref, computed } from 'vue'
import { createDictation, errorMessage } from '../utils/api'
import ExampleField from './ExampleField.vue'
import ExampleCheckbox from './ExampleCheckbox.vue'

const emit = defineEmits<{ created: [] }>()

const dictation = ref('')
const error = ref('')
const isChecked = ref(false)
const submitted = ref(false)

const hasText = computed(() => dictation.value.trim().length > 0)
const canSubmit = computed(() => isChecked.value && hasText.value && !submitted.value)

const statusText = computed(() => {
  if (submitted.value) return 'Diktat wird gesendet.'
  if (!hasText.value && !isChecked.value) return 'Erst Text eingeben und bestätigen.'
  if (!hasText.value) return 'Erst Text eingeben.'
  if (!isChecked.value) return 'Erst bestätigen.'
  return 'Bereit zum Senden.'
})

async function submit() {
  if (!canSubmit.value) return
  error.value = ''

  submitted.value = true
  try {
    await createDictation(dictation.value)
    dictation.value = ''
    isChecked.value = false
    emit('created')
  } catch (reason) {
    error.value = errorMessage(reason)
  } finally {
    submitted.value = false
  }
}
</script>

<template>
  <form class="new-dictation" @submit.prevent="submit" @keydown.ctrl.enter.prevent="submit">
    <div class="new-dictation-intro">
      <label for="dictation-text" class="new-dictation-header">Neues Diktat</label>
      <p id="dictation-hint" class="dictation-hint-text">
        Den Text so eingeben, wie er diktiert wurde. Ein erfundener Satz genügt.
      </p>
    </div>
    <ExampleField
      label="So kann ein Diktat aussehen"
      text="Herzinsuffizienz. Bisoprolol 1,25 mg 1-0-0, Torasemid 10 mg 1-0-0. Kalium 4,6 mmol/l."
    />
    <!-- Read-only while sending, because text added then would be lost. -->
    <textarea
      id="dictation-text"
      v-model="dictation"
      rows="14"
      aria-describedby="dictation-hint"
      :readonly="submitted"
    ></textarea>
    <ExampleCheckbox
      v-model="isChecked"
      label="Der Text ist erfunden und enthält keine echten Patientendaten."
    />
    <div class="submit-row">
      <button type="submit" class="primary" :disabled="!canSubmit">
        Diktat senden
        <span class="submit-row__shortcut">Strg+Enter</span>
      </button>
      <span class="submit-row__status" role="status">{{ statusText }}</span>
    </div>

    <p v-if="error" class="error" role="alert">{{ error }}</p>
  </form>
</template>

<style scoped>
.new-dictation-intro {
  display: grid;
  gap: var(--space-2);
}

.new-dictation-header {
  font: var(--text-title);
}

.dictation-hint-text {
  margin: 0;
  font: var(--text-description);
  color: var(--text-secondary);
}

.new-dictation {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  gap: var(--space-5);
  max-width: 46rem;
  padding: var(--space-5);
}

textarea {
  width: 100%;
  padding: var(--space-6);
  border: 1px solid var(--line);
  border-radius: 2px;
  background: var(--bg);
  font: var(--text-body);
}

.submit-row {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: var(--space-2) var(--space-4);
}

.submit-row__shortcut {
  margin-inline-start: var(--space-2);
}

.submit-row__shortcut,
.submit-row__status {
  font: var(--text-meta);
}
</style>
