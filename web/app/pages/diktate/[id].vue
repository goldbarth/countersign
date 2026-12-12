<script setup lang="ts">
import { onMounted } from 'vue'
import { useDictation } from '../../composables/useDictation'

definePageMeta({ keepalive: true })

const route = useRoute()
const { selected, error, select, onReviewed } = useDictation()

onMounted(() => {
  void select(String(route.params.id))
})
</script>

<template>
  <main>
    <p v-if="error" role="alert">{{ error }}</p>
    <DictationReview v-if="selected" :dictation="selected" @reviewed="onReviewed" />
    <p v-else-if="!error">Das Diktat wird geladen.</p>
  </main>
</template>
