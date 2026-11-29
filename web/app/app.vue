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

onMounted(loadModel)
</script>

<template>
  <main>
    <h1>Countersign</h1>
  </main>
</template>
