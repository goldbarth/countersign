<script setup lang="ts">
export type DotState = 'active' | 'running' | 'open' | 'paused' | 'concluded'

defineProps<{ state: DotState; label: string }>()
</script>

<template>
  <span :class="['status-dot', state]">
    <span class="dot" aria-hidden="true"></span>
    {{ label }}
  </span>
</template>

<style scoped>
.status-dot {
  display: inline-flex;
  align-items: center;
  gap: 7px;
  font: var(--text-meta);
  color: var(--status-live);
  white-space: nowrap;
}

.dot {
  flex: none;
  width: 7px;
  height: 7px;
  border-radius: 50%;
  background: currentColor;
}

.active .dot,
.running .dot {
  box-shadow: var(--dot-live);
}

.open,
.paused,
.concluded {
  color: var(--status-rest);
}

.open .dot,
.paused .dot {
  background: transparent;
  box-shadow: inset 0 0 0 1.5px var(--mark-dim);
}
</style>
