<script setup lang="ts">
import { onMounted, reactive, ref, useTemplateRef } from 'vue'
import type { Condition, Entry, MedicationStatement, Observation } from '../utils/api'
import {
  CLINICAL_LABELS,
  MEDICATION_LABELS,
  PRESENCE_LABELS,
  TYPE_LABELS,
  VERIFICATION_LABELS,
} from '../utils/suggestions'

/** `entry` is the start of the change: the suggestion or an earlier correction of it. */
const props = defineProps<{ entry: Entry; original: Entry }>()
const emit = defineEmits<{ apply: [entry: Entry]; cancel: [] }>()

type Fields<T extends Entry> = { [K in Exclude<keyof T, 'resource_type' | 'name'>]: T[K] | null }

const name = ref(props.entry.name)
const type = ref(props.entry.resource_type)
// One draft per type, so that nothing gets lost if the type is changed back.
// After a change of the type, the status is empty, because it must be a decision too.
const drafts = reactive<{
  Condition: Fields<Condition>
  MedicationStatement: Fields<MedicationStatement>
  Observation: Fields<Observation>
}>({
  Condition: { verification_status: null, clinical_status: null },
  MedicationStatement: {
    status: null,
    dose: null,
    dose_unit: null,
    frequency: null,
    duration: null,
  },
  Observation: { presence: null, value: null, unit: null },
})
Object.assign(drafts[props.original.resource_type], props.original)
Object.assign(drafts[props.entry.resource_type], props.entry)

const REQUIRED = {
  name: 'Der Name fehlt.',
  verification_status: 'Die Sicherheit fehlt.',
  clinical_status: 'Der Verlauf fehlt.',
  status: 'Die Einnahme fehlt.',
  presence: 'Das Vorkommen fehlt.',
}

const error = ref('')
const nameField = useTemplateRef('nameField')

onMounted(() => nameField.value?.focus())

/** Without surrounding spaces. An empty field is null. */
function readForm(): Record<string, string | null> {
  const draft = { ...drafts[type.value], resource_type: type.value, name: name.value }
  const entry = Object.fromEntries(
    Object.entries(draft).map(([field, value]: [string, string | null]) => [
      field,
      value?.trim() || null,
    ]),
  )
  if (entry.verification_status === 'refuted') entry.clinical_status = null
  return entry
}

function apply() {
  const entry = readForm()
  const missing = Object.entries(REQUIRED).find(
    ([field]) =>
      entry[field] === null &&
      !(field === 'clinical_status' && entry.verification_status === 'refuted'),
  )
  if (missing) {
    error.value = missing[1]
    return
  }

  // Compared with the exact suggestion, because replacing an empty text with null is a change.
  const original = Object.entries(props.original)
  // Otherwise, the suggestion would count as corrected although it was right.
  if (original.every(([field, value]) => entry[field] === value)) {
    error.value = 'Es wurde nichts geändert. Zum Annehmen abbrechen und „Annehmen“ wählen.'
    return
  }
  emit('apply', entry as unknown as Entry)
}
</script>

<template>
  <form @submit.prevent="apply" @keydown.esc.stop.prevent="$emit('cancel')">
    <label class="wide">Name <input ref="nameField" v-model="name" name="name" /></label>
    <label class="wide">
      Art
      <select v-model="type" name="resource_type">
        <option v-for="(label, value) in TYPE_LABELS" :key="value" :value="value">
          {{ label }}
        </option>
      </select>
    </label>

    <template v-if="type === 'Condition'">
      <label>
        Sicherheit
        <select v-model="drafts.Condition.verification_status" name="verification_status">
          <option v-for="(label, value) in VERIFICATION_LABELS" :key="value" :value="value">
            {{ label }}
          </option>
        </select>
      </label>
      <label v-if="drafts.Condition.verification_status !== 'refuted'">
        Verlauf
        <select v-model="drafts.Condition.clinical_status" name="clinical_status">
          <option v-for="(label, value) in CLINICAL_LABELS" :key="value" :value="value">
            {{ label }}
          </option>
        </select>
      </label>
    </template>

    <template v-else-if="type === 'MedicationStatement'">
      <label class="wide">
        Einnahme
        <select v-model="drafts.MedicationStatement.status" name="status">
          <option v-for="(label, value) in MEDICATION_LABELS" :key="value" :value="value">
            {{ label }}
          </option>
        </select>
      </label>
      <label>Dosis <input v-model="drafts.MedicationStatement.dose" name="dose" /></label>
      <label
        >Einheit <input v-model="drafts.MedicationStatement.dose_unit" name="dose_unit"
      /></label>
      <label
        >Häufigkeit <input v-model="drafts.MedicationStatement.frequency" name="frequency"
      /></label>
      <label>Dauer <input v-model="drafts.MedicationStatement.duration" name="duration" /></label>
    </template>

    <template v-else>
      <label class="wide">
        Vorkommen
        <select v-model="drafts.Observation.presence" name="presence">
          <option v-for="(label, value) in PRESENCE_LABELS" :key="value" :value="value">
            {{ label }}
          </option>
        </select>
      </label>
      <label>Wert <input v-model="drafts.Observation.value" name="value" /></label>
      <label>Einheit <input v-model="drafts.Observation.unit" name="unit" /></label>
    </template>

    <p v-if="error" class="error wide" role="alert">{{ error }}</p>
    <div class="wide">
      <button type="submit" class="primary">Änderung übernehmen</button>
      <button type="button" @click="$emit('cancel')">Abbrechen <kbd>Esc</kbd></button>
    </div>
  </form>
</template>

<style scoped>
form {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  min-width: 0;
  gap: 0.6rem;
  margin-top: 0.75rem;
}

label {
  display: grid;
  gap: 0.15rem;
  font: var(--text-meta);
  color: var(--text-tertiary);
}

input,
select {
  width: 100%;
  min-width: 0;
  padding: 0.35rem 0.5rem;
  border: var(--stroke) solid var(--line);
  border-radius: var(--radius);
  background: var(--bg);
  color: var(--text);
  font: 400 15px/1.45 var(--font-sans);
}

.wide {
  grid-column: 1 / -1;
}

div {
  display: flex;
  flex-wrap: wrap;
  gap: 0.4rem;
}
</style>
