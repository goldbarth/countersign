<script setup lang="ts">
import { computed, nextTick, ref, useTemplateRef } from 'vue'
import { useReviewTime } from '../composables/useReviewTime'
import {
  ApiError,
  errorMessage,
  saveReview,
  type DictationDetails,
  type Review,
  type ReviewLog,
} from '../utils/api'
import { INTERFACE_VERSION } from '../utils/interface-version'
import { needsAttention, sortByAttention } from '../utils/suggestions'
import DictationText from './DictationText.vue'
import SuggestionCard from './SuggestionCard.vue'

const props = defineProps<{ dictation: DictationDetails }>()
const emit = defineEmits<{ reviewed: [id: string] }>()

const ALREADY_REVIEWED =
  'Dieses Diktat wurde schon geprüft. Es gilt die bereits gespeicherte Prüfung.'

const suggestions = computed(() => sortByAttention(props.dictation.suggestions ?? []))
const groups = computed(() =>
  [
    { title: 'Genau prüfen', attention: true },
    { title: 'Belegt mit hoher Konfidenz', attention: false },
  ]
    .map((group) => ({
      ...group,
      suggestions: suggestions.value.filter((s) => needsAttention(s) === group.attention),
    }))
    .filter((group) => group.suggestions.length > 0),
)

/** By suggestion ID. Only in this window until everything is saved together. */
const decisions = ref<Record<string, Review>>({})
const editing = ref(new Set<string>())
const activeId = ref<string | null>(null)

const saving = ref(false)
/** The API has a review, even if the dictation here is not updated yet. */
const closed = ref(false)
const savedHere = ref(false)
const saveError = ref('')

const reviewed = computed(() => props.dictation.reviewed_at !== null)

const list = useTemplateRef('list')
const reviewTime = useReviewTime(
  () => props.dictation.status === 'ready' && !reviewed.value,
  () => list.value?.querySelector('.suggestion, .notice') ?? null,
)
/** Only for the measurement. Nothing on the screen depends on it. */
const events: ReviewLog['events'] = []

const locked = computed(() => reviewed.value || saving.value || closed.value)
const decided = computed(() => Object.keys(decisions.value).length)
const canSave = computed(
  () =>
    props.dictation.status === 'ready' &&
    !locked.value &&
    editing.value.size === 0 &&
    decided.value === suggestions.value.length,
)
const error = computed(() => {
  if (!reviewed.value) return saveError.value
  const lost = !saving.value && !savedHere.value && decided.value + editing.value.size > 0
  return lost ? ALREADY_REVIEWED : ''
})

function reviewOf(id: string): Review | undefined {
  if (!reviewed.value) return decisions.value[id]
  return suggestions.value.find((suggestion) => suggestion.id === id)?.review ?? undefined
}

const dictationText = useTemplateRef('dictationText')

async function jumpTo(id: string) {
  activeId.value = id
  await nextTick()
  dictationText.value?.jumpToActive()
}

/** Focusing a suggestion also selects it and jumps to its evidence. */
async function focusSuggestion(id: string) {
  await nextTick()
  const index = suggestions.value.findIndex((suggestion) => suggestion.id === id)
  const element = list.value?.querySelectorAll<HTMLElement>('.suggestion')[index]
  element?.focus({ preventScroll: true })
  element?.scrollIntoView({ block: 'nearest' })
}

function onFocus(id: string) {
  if (id !== activeId.value) void jumpTo(id)
}

function move(step: 1 | -1) {
  const index = suggestions.value.findIndex(({ id }) => id === activeId.value)
  const next = suggestions.value[index + step]
  if (next) void focusSuggestion(next.id)
}

function decide(id: string, review: Review) {
  if (locked.value) return
  decisions.value[id] = review
  events.push({ suggestion_id: id, decision: review.decision, active_ms: reviewTime() })
  editing.value.delete(id)

  const index = suggestions.value.findIndex((suggestion) => suggestion.id === id)
  const following = [...suggestions.value.slice(index + 1), ...suggestions.value.slice(0, index)]
  const next = following.find((suggestion) => !decisions.value[suggestion.id])
  void focusSuggestion(next?.id ?? id)
}

function edit(id: string) {
  if (locked.value) return
  editing.value.add(id)
  onFocus(id)
}

function cancel(id: string) {
  editing.value.delete(id)
  void focusSuggestion(id)
}

async function save() {
  if (!canSave.value) return
  saving.value = true
  saveError.value = ''
  const id = props.dictation.id
  try {
    await saveReview(id, decisions.value, {
      interface_version: INTERFACE_VERSION,
      active_ms: reviewTime(),
      compact_suggestion_ids: suggestions.value
        .filter((suggestion) => !needsAttention(suggestion))
        .map(({ id }) => id),
      events,
    })
    savedHere.value = true
    closed.value = true
  } catch (reason) {
    // The dictation is ready, so a conflict means that there already is a review.
    closed.value = reason instanceof ApiError && reason.status === 409
    saveError.value = closed.value ? ALREADY_REVIEWED : errorMessage(reason)
  } finally {
    saving.value = false
  }
  if (closed.value) emit('reviewed', id)
}

function runShortcut(key: string, id: string): boolean {
  if (key === 't') void jumpTo(id)
  else if (locked.value || editing.value.has(id)) return false
  else if (key === 'a') decide(id, { decision: 'accepted', entry: null })
  else if (key === 'v') decide(id, { decision: 'rejected', entry: null })
  else if (key === 'e') edit(id)
  else return false
  return true
}

/** Only works while the focus is in the list, so it never gets in the way elsewhere. */
function onKeydown(event: KeyboardEvent) {
  if (event.ctrlKey || event.metaKey || event.altKey) return
  if ((event.target as Element).closest('input, select, textarea')) return

  if (event.key === 'ArrowDown' || event.key === 'ArrowUp') {
    event.preventDefault()
    move(event.key === 'ArrowDown' ? 1 : -1)
  } else if (!event.repeat && activeId.value) {
    // A held key must not decide on one suggestion after the other.
    if (runShortcut(event.key.toLowerCase(), activeId.value)) event.preventDefault()
  }
}

function onSaveShortcut(event: KeyboardEvent) {
  if (!event.repeat) void save()
}
</script>

<template>
  <div class="review">
    <section class="paper" aria-label="Diktat" tabindex="0">
      <DictationText
        ref="dictationText"
        :text="dictation.text"
        :suggestions="suggestions"
        :active-id="activeId"
      />
    </section>

    <section
      class="suggestions"
      aria-label="Vorschläge"
      @keydown.ctrl.enter.prevent="onSaveShortcut"
    >
      <div v-if="dictation.status !== 'ready'" class="notice" role="status">
        <template v-if="dictation.status === 'waiting'">
          <h2>Das Diktat wartet auf die Extraktion.</h2>
          <p>Es kann schon gelesen werden.</p>
        </template>
        <template v-else-if="dictation.status === 'running'">
          <h2>Die Extraktion läuft.</h2>
          <p>Das Diktat kann schon gelesen werden. Alle Vorschläge erscheinen zusammen.</p>
        </template>
        <template v-else>
          <h2>Die Extraktion ist fehlgeschlagen.</h2>
          <p v-if="dictation.error">Grund: {{ dictation.error }}</p>
          <p>Für einen neuen Versuch den Text noch einmal als neues Diktat senden.</p>
        </template>
      </div>

      <template v-else>
        <div ref="list" class="list" @keydown="onKeydown">
          <div v-if="suggestions.length === 0" class="notice">
            <h2>Keine Vorschläge gefunden.</h2>
            <p v-if="!reviewed">Das Diktat lesen und die Prüfung dann speichern.</p>
          </div>
          <template v-for="group in groups" :key="group.title">
            <h2 :class="{ attention: group.attention }">
              {{ group.title }} ({{ group.suggestions.length }})
            </h2>
            <ul>
              <SuggestionCard
                v-for="suggestion in group.suggestions"
                :key="suggestion.id"
                :suggestion="suggestion"
                :review="reviewOf(suggestion.id)"
                :active="suggestion.id === activeId"
                :editing="editing.has(suggestion.id)"
                :reviewed="reviewed"
                :locked="locked"
                :tabindex="suggestion.id === (activeId ?? suggestions[0]?.id) ? 0 : -1"
                @click="jumpTo(suggestion.id)"
                @focusin="onFocus(suggestion.id)"
                @decide="decide(suggestion.id, $event)"
                @edit="edit(suggestion.id)"
                @cancel="cancel(suggestion.id)"
              />
            </ul>
          </template>
        </div>

        <footer>
          <p v-if="error" class="error" role="alert">{{ error }}</p>
          <p v-if="reviewed || savedHere" role="status">Die Prüfung ist gespeichert.</p>
          <template v-else>
            <div class="sign">
              <p role="status">
                {{ decided }} von {{ suggestions.length }} entschieden
                <span v-if="editing.size > 0">
                  Offene Änderungen zuerst übernehmen oder abbrechen.
                </span>
              </p>
              <button type="button" class="primary" :disabled="!canSave" @click="save">
                Prüfung speichern
              </button>
            </div>
            <p class="shortcuts">
              <span><kbd>↑</kbd> <kbd>↓</kbd> wechseln</span>
              <span><kbd>T</kbd> Textstelle</span>
              <span><kbd>A</kbd> annehmen</span>
              <span><kbd>E</kbd> ändern</span>
              <span><kbd>V</kbd> verwerfen</span>
              <span><kbd>Strg+Enter</kbd> speichern</span>
            </p>
          </template>
        </footer>
      </template>
    </section>
  </div>
</template>

<style scoped>
.review {
  display: grid;
  flex: 1;
  grid-template-columns: minmax(0, 1fr) minmax(0, 1fr);
  min-height: 0;
}

.paper {
  padding: 2rem 2.25rem;
  overflow-y: auto;
  background: var(--bg);
}

.suggestions {
  display: flex;
  flex-direction: column;
  min-height: 0;
}

.list {
  flex: 1;
  padding: 1.25rem;
  overflow-y: auto;
}

.notice {
  display: grid;
  gap: 0.35rem;
  padding: 1.25rem;
}

.list .notice {
  padding: 0;
}

/* The bar has the color of the marks in the text, so it also explains them. */
.list > h2 {
  margin-bottom: 0.6rem;
  border-bottom: 3px dotted var(--sure-edge);
}

.list > h2.attention {
  border-bottom: 3px solid var(--marker-edge);
}

.list > ul {
  display: grid;
  gap: 0.5rem;
  margin: 0 0 1.75rem;
  padding: 0;
  list-style: none;
}

footer {
  display: grid;
  gap: 0.6rem;
  padding: 0.9rem 1.25rem;
  border-top: 2px solid var(--line);
}

.sign {
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem 1rem;
  align-items: center;
  justify-content: space-between;
}

.shortcuts {
  display: flex;
  flex-wrap: wrap;
  gap: 0.2rem 1rem;
  color: var(--text-tertiary);
  font-size: 0.875rem;
}

kbd {
  padding: 0 0.3rem;
  border: 1px solid var(--line);
  border-radius: 3px;
  background: var(--bg);
  font: inherit;
}

@media (max-width: 60rem) {
  .review {
    display: block;
  }

  /* Stays visible, so that a jump does not leave the suggestions. */
  .paper {
    position: sticky;
    z-index: 1;
    top: 0;
    max-height: 40vh;
    padding: 1rem;
    border-bottom: 2px solid var(--text);
  }
}

@media (prefers-reduced-motion: no-preference) {
  .paper {
    scroll-behavior: smooth;
  }
}
</style>
