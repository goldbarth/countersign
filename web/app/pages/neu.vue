<script setup lang="ts">
import { onActivated, onDeactivated } from 'vue'
import type { DictationSummary } from '../utils/api'

definePageMeta({ keepalive: true })

let active = true
onActivated(() => {
  active = true
})
onDeactivated(() => {
  active = false
})

function onCreated(dictation: DictationSummary) {
  if (active) return navigateTo(`/diktate/${dictation.id}`)
}
</script>

<template>
  <NewDictation @created="onCreated" />
</template>
