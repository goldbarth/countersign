import { onActivated, onDeactivated, onMounted, onUnmounted, ref, watch } from 'vue'

/**
 * Measures the review time (docs/messung.md). It starts when the first suggestion is on the
 * screen, which can need scrolling in a small window. Scrolling away later does not stop it.
 * It pauses while the component is inactive in <KeepAlive> or the window is not visible.
 */
export function useReviewTime(
  hasSuggestions: () => boolean,
  firstSuggestion: () => Element | null,
) {
  const active = ref(false)
  const windowVisible = ref(false)
  const seen = ref(false)
  let observer: IntersectionObserver | undefined
  let total = 0
  let runningSince: number | null = null

  function updateVisibility() {
    windowVisible.value = document.visibilityState === 'visible'
  }

  onMounted(() => {
    active.value = true
    updateVisibility()
    document.addEventListener('visibilitychange', updateVisibility)
  })
  onUnmounted(() => {
    document.removeEventListener('visibilitychange', updateVisibility)
    observer?.disconnect()
  })
  onActivated(() => (active.value = true))
  onDeactivated(() => (active.value = false))

  /** In whole milliseconds. Unlike the clock, it never jumps. */
  function elapsed(): number {
    const running = runningSince === null ? 0 : performance.now() - runningSince
    return Math.round(total + running)
  }

  // Both watchers run after the update of the page, so that the suggestions really are there.
  watch(
    () => active.value && hasSuggestions(),
    (ready) => {
      observer?.disconnect()
      const element = ready && !seen.value ? firstSuggestion() : null
      if (!element) return
      observer = new IntersectionObserver((entries) => {
        if (!entries.some((entry) => entry.isIntersecting)) return
        seen.value = true
        observer?.disconnect()
      })
      observer.observe(element)
    },
    { flush: 'post' },
  )

  watch(
    () => active.value && windowVisible.value && hasSuggestions() && seen.value,
    (running) => {
      if (runningSince !== null) total += performance.now() - runningSince
      runningSince = running ? performance.now() : null
    },
    { flush: 'post' },
  )

  return elapsed
}
