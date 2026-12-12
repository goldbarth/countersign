import { computed, onActivated, onDeactivated, onMounted, onUnmounted, ref } from 'vue'
import {
  errorMessage,
  getDictation,
  listDictations,
  type DictationDetails,
  type DictationSummary,
} from '../utils/api'

const POLL_INTERVAL_MS = 2000

export function useDictation() {
  const dictations = ref<DictationSummary[]>([])
  // Stored by ID, so that a late answer can never appear at another dictation.
  const details = ref<Record<string, DictationDetails>>({})
  /** Null on the list page, where no single dictation is open. */
  const selectedId = ref<string | null>(null)
  const selected = computed(() => (selectedId.value ? details.value[selectedId.value] : undefined))
  const error = ref('')

  const newestRequest: Record<string, number> = {}

  /** Ignores the result, and also an error, if the same thing was requested again meanwhile. */
  async function loadNewest<T>(key: string, load: () => Promise<T>, show: (result: T) => void) {
    const request = (newestRequest[key] = (newestRequest[key] ?? 0) + 1)
    try {
      const result = await load()
      if (newestRequest[key] === request) show(result)
    } catch (reason) {
      if (newestRequest[key] === request) throw reason
    }
  }

  function loadList() {
    return loadNewest('list', listDictations, (result) => (dictations.value = result))
  }

  function loadDetails(id: string) {
    return loadNewest(
      id,
      () => getDictation(id),
      (result) => (details.value[id] = result),
    )
  }

  /** Shows an error until the next successful attempt. */
  async function attempt(action: () => Promise<void>) {
    try {
      await action()
      error.value = ''
    } catch (reason) {
      error.value = errorMessage(reason)
    }
  }

  function refresh() {
    return attempt(async () => {
      await loadList()
      const current = dictations.value.find(({ id }) => id === selectedId.value)
      const shown = selected.value
      const outdated =
        current && (shown?.status !== current.status || shown.reviewed_at !== current.reviewed_at)
      if (outdated) await loadDetails(current.id)
    })
  }

  function select(id: string) {
    selectedId.value = id
    return attempt(() => loadDetails(id))
  }

  function onReviewed(id: string) {
    return attempt(async () => {
      await Promise.all([loadDetails(id), loadList()])
    })
  }

  let timer: ReturnType<typeof setTimeout> | undefined
  let active = false
  let polling = false

  async function poll() {
    polling = true
    await refresh()
    polling = false
    if (active) timer = setTimeout(poll, POLL_INTERVAL_MS)
  }

  function startPolling() {
    if (active) return
    active = true
    if (!polling) void poll()
  }

  function stopPolling() {
    active = false
    clearTimeout(timer)
  }

  onMounted(startPolling)
  onActivated(startPolling)
  onDeactivated(stopPolling)
  onUnmounted(stopPolling)

  return { dictations, selected, error, select, onReviewed }
}
