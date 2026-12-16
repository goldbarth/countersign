<script setup lang="ts">
import { onActivated, onDeactivated } from 'vue'

definePageMeta({ keepalive: true })

let active = true
onActivated(() => {
  active = true
})
onDeactivated(() => {
  active = false
})

function onCreated() {
  if (active) return navigateTo('/')
}
</script>

<template>
  <NewDictation @created="onCreated" />
</template>
