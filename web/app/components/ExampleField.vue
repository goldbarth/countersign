<script setup lang="ts">
defineProps<{
  label: string
  text: string
}>()
</script>

<template>
  <figure class="example">
    <figcaption class="example__label">{{ label }}</figcaption>
    <p class="example__text">„{{ text }}“</p>
  </figure>
</template>

<style scoped>
.example {
  margin: 0;
  padding: var(--space-4) var(--space-5);
  border: var(--stroke) solid var(--line);
  border-radius: var(--radius);
  background: var(--bg);
}

.example__label {
  margin-bottom: var(--space-1);
  font: var(--text-meta);
  color: var(--text-tertiary);
}

.example__text {
  margin: 0;
  font: var(--text-body);
  color: var(--text-secondary);
}
</style>
