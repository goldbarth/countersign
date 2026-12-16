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
  border: 1px solid #cfd6d3;
  border-radius: 4px;
  background: #f4f6f5;
  font: var(--text-description);
  color: #1c2321;
  cursor: pointer;
}

.example-checkbox__input {
  flex-shrink: 0;
  width: 1rem;
  height: 1rem;
  margin: 0;
  accent-color: #3f5f55;
  cursor: pointer;
}
</style>
