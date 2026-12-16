<script setup lang="ts">
defineProps<{
  label: string
}>()

const checked = defineModel<boolean>({ default: false })
</script>

<template>
  <label class="example-checkbox">
    <input v-model="checked" type="checkbox" class="example-checkbox__input" />
    <span>{{ label }}</span>
  </label>
</template>

<style scoped>
.example-checkbox {
  display: flex;
  align-items: center;
  gap: var(--space-3);
  padding: var(--space-3) var(--space-4);
  border: var(--stroke) solid var(--line);
  border-radius: var(--radius);
  background: var(--bg);
  font: var(--text-description);
  color: var(--text);
  cursor: pointer;
}

.example-checkbox__input {
  flex-shrink: 0;
  width: 1rem;
  height: 1rem;
  margin: 0;
  accent-color: var(--accent);
  cursor: pointer;
}
</style>
