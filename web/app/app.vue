<script setup lang="ts">
import { onMounted } from 'vue'

// Only saves waiting time later. If it fails, the app still works, so a warning is enough.
async function loadModel() {
  try {
    const response = await fetch('/api/model/load', { method: 'POST' })
    if (!response.ok) console.warn('The model could not be loaded:', await response.text())
  } catch (error) {
    console.warn('The API is not reachable:', error)
  }
}

onMounted(() => {
  void loadModel()
})
</script>

<template>
  <NuxtLayout>
    <NuxtPage />
  </NuxtLayout>
</template>

<style>
*,
*::before,
*::after {
  box-sizing: border-box;
}

body {
  margin: 0;
  background: var(--surface);
  color: var(--text);
  font: 1rem/1.45 var(--font-sans);
}

button,
input,
select,
textarea {
  font: inherit;
  color: inherit;
}

button {
  padding: 0.3rem 0.7rem;
  border: 1px solid var(--line);
  border-radius: 4px;
  background: transparent;
  cursor: pointer;
}

button:hover:not(:disabled) {
  border-color: var(--accent);
}

button:disabled {
  color: var(--text-tertiary);
  background: var(--surface);
  cursor: not-allowed;
}

button.primary:not(:disabled) {
  border-color: var(--project-surface);
  background: var(--project-surface);
  color: var(--project-text);
}

:focus-visible {
  outline: 2px solid var(--focus);
  outline-offset: 2px;
}

h1,
h2,
h3,
p {
  margin: 0;
}

h2 {
  font-size: 1.125rem;
}

.error {
  color: var(--text);
  font-weight: 500;
}
</style>
