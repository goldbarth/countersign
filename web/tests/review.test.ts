import { enableAutoUnmount, flushPromises, type DOMWrapper } from '@vue/test-utils'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import type { DictationDetails, Entry, Suggestion } from '../app/utils/api'
import { button, FakeApi } from './fake-api'
import {
  condition,
  dictation,
  medication,
  observation,
  suggestion,
  supported,
  unsupported,
} from './fixtures'
import { mountPages } from './page-test-utils'

const scroll = vi.fn()

enableAutoUnmount(afterEach)
beforeEach(() => {
  vi.useFakeTimers()
  scroll.mockClear()
  Element.prototype.scrollIntoView = scroll
})
afterEach(() => {
  vi.useRealTimers()
  vi.unstubAllGlobals()
})

async function open(first: DictationDetails, ...others: DictationDetails[]) {
  const api = new FakeApi([first, ...others])
  const app = mountPages(`/diktate/${first.id}`)
  await flushPromises()
  return { api, app }
}

/** Opens a dictation with these suggestions. Their order is the one on the screen. */
function review(...suggestions: Suggestion[]) {
  return open(dictation('d', { suggestions }))
}

type App = Awaited<ReturnType<typeof open>>['app']

async function select(app: App, id: string) {
  await app.goTo(`/diktate/${id}`)
}

const cards = (app: App) => app.findAll<HTMLElement>('.suggestion')
const card = (app: App, index: number) => cards(app)[index]!
const active = (app: App) => cards(app).findIndex((c) => c.attributes('aria-current') === 'true')
const save = (app: App) => button(app, 'Prüfung speichern')
const canSave = (app: App) => !save(app).element.disabled
const pressed = (parent: DOMWrapper<Element>) =>
  parent.findAll('[aria-pressed=true]').map((b) => b.text().split(/\s/)[0])

type ButtonContainer = Pick<DOMWrapper<Element>, 'findAll'>

async function click(parent: ButtonContainer, text: string) {
  await button(parent, text).trigger('click')
  await flushPromises()
}

async function press(key: string, options: KeyboardEventInit = {}) {
  // Vue ignores a bubbling event that is not newer than the listener. The fake clock stands still.
  vi.advanceTimersByTime(1)
  const event = new KeyboardEvent('keydown', {
    key,
    bubbles: true,
    cancelable: true,
    ...options,
  })
  document.activeElement!.dispatchEvent(event)
  await flushPromises()
}

/** The elements that were scrolled to, without the suggestions themselves. */
const jumps = () =>
  (scroll.mock.contexts as Element[]).filter((e) => e.matches('mark')).map((e) => e.textContent)

/** Without the log, which has its own tests (measurement.test.ts). */
function sentDecisions(api: FakeApi) {
  return api.sent('/dictations/d/review').map((request) => {
    const { decisions } = request.body as { decisions: unknown }
    return { decisions }
  })
}

describe('suggestions', () => {
  it('shows what needs attention in detail first and the rest compactly below', async () => {
    const { app } = await review(
      suggestion('sure', { confidence: 0.97 }),
      suggestion('unsure', { entry: condition, evidence: 'V. a. Pneumonie', confidence: 0.6 }),
      suggestion('unsupported', {
        entry: medication,
        evidence: 'Ramipril 10 mg',
        confidence: 0.99,
        fact_check: unsupported('dose_not_in_evidence'),
      }),
    )

    expect(cards(app).map((c) => c.classes('compact'))).toEqual([false, false, true])

    expect(card(app, 0).text()).toMatch(/Medikation\s*Ramipril/)
    for (const part of ['5 mg', '1-0-0', 'aktuell', 'Konfidenz 99 %', 'Nicht belegt']) {
      expect(card(app, 0).text()).toContain(part)
    }
    expect(card(app, 0).text()).toContain('Die Dosis steht nicht in der Textstelle.')
    expect(card(app, 0).text()).toContain('Ramipril 10 mg')

    for (const part of ['Diagnose', 'Pneumonie', 'Verdacht', 'V. a. Pneumonie', '60 %']) {
      expect(card(app, 1).text()).toContain(part)
    }
    for (const part of ['Befund', 'Fieber', 'nicht vorhanden', 'Konfidenz 97 %']) {
      expect(card(app, 2).text()).toContain(part)
    }
  })

  it('keeps the order when decisions are made', async () => {
    const { app } = await review(
      suggestion('b', { entry: medication, confidence: 0.95 }),
      suggestion('a', { entry: condition, confidence: 0.5 }),
    )
    const names = () => cards(app).map((c) => c.get('h3').text())
    const before = names()

    await click(card(app, 0), 'Verwerfen')

    expect(names()).toEqual(before)
  })

  it('says if there are none, and the review can still be saved', async () => {
    const { api, app } = await review()
    expect(app.get('.suggestions').text()).toContain('Keine Vorschläge gefunden.')

    await save(app).trigger('click')
    await flushPromises()

    expect(sentDecisions(api)).toEqual([{ decisions: [] }])
  })
})

describe('evidence', () => {
  const text = '🙂 Ramipril 5 mg und ASS.\nKein Fieber.'
  const suggestions = [
    suggestion('a', { entry: medication, confidence: 0.5, fact_check: supported(2, 15) }),
    suggestion('b', { entry: condition, confidence: 0.6, fact_check: supported(11, 23) }),
    suggestion('c', { confidence: 0.95, fact_check: supported(25, 36) }),
  ]
  const openText = () => open(dictation('d', { text, suggestions }))
  const marks = (app: App, selector = 'mark') => app.findAll(selector).map((m) => m.text())

  it('marks all evidence by how much attention it needs and keeps the text', async () => {
    const { app } = await openText()

    expect(marks(app, 'mark.attention')).toEqual(['Ramipril', '5 mg', 'und ASS'])
    expect(marks(app, 'mark:not(.attention)')).toEqual(['Kein Fieber'])
    expect(app.get('.dictation-text').element.textContent).toBe(text)
  })

  it('jumps to the evidence on every click and highlights all of it', async () => {
    const { app } = await openText()
    expect(marks(app, 'mark.active')).toEqual([])

    await card(app, 1).trigger('click')
    expect(marks(app, 'mark.active')).toEqual(['5 mg', 'und ASS'])
    expect(jumps()).toEqual(['5 mg'])

    await card(app, 1).trigger('click')
    expect(jumps()).toEqual(['5 mg', '5 mg'])

    await card(app, 2).trigger('click')
    expect(marks(app, 'mark.active')).toEqual(['Kein Fieber'])
    expect(jumps().at(-1)).toBe('Kein Fieber')
  })

  it('explains that there is nothing to jump to if the evidence is not in the text', async () => {
    const { app } = await review(
      suggestion('a', { fact_check: unsupported('evidence_not_found') }),
      suggestion('b', { fact_check: supported(0, 7) }),
    )
    const notice = 'Zu diesem Vorschlag gibt es keine Textstelle im Diktat.'

    await card(app, 0).trigger('click')
    expect(app.get('section[aria-label=Diktat]').text()).toContain(notice)
    expect(jumps()).toEqual([])

    await card(app, 1).trigger('click')
    expect(app.get('section[aria-label=Diktat]').text()).not.toContain(notice)
  })
})

describe('decisions', () => {
  const two = () => [
    suggestion('a', { entry: medication, confidence: 0.5 }),
    suggestion('b', { entry: observation, confidence: 0.95 }),
  ]

  it('start empty, can be changed and are sent together at the end', async () => {
    const { api, app } = await review(...two())
    expect(app.findAll('[aria-pressed=true]')).toEqual([])
    expect(app.findAll('button').filter((b) => /alle/i.test(b.text()))).toEqual([])
    expect(app.text()).toContain('0 von 2 entschieden')
    expect(canSave(app)).toBe(false)

    await click(card(app, 0), 'Annehmen')
    expect(pressed(card(app, 0))).toEqual(['Annehmen'])
    expect(app.text()).toContain('1 von 2 entschieden')
    expect(canSave(app)).toBe(false)

    await click(card(app, 1), 'Annehmen')
    await click(card(app, 0), 'Verwerfen')
    expect(pressed(card(app, 0))).toEqual(['Verwerfen'])
    expect(canSave(app)).toBe(true)
    expect(sentDecisions(api)).toEqual([])

    await save(app).trigger('click')
    await flushPromises()
    expect(sentDecisions(api)).toEqual([
      {
        decisions: expect.arrayContaining([
          { suggestion_id: 'a', decision: 'rejected', entry: null },
          { suggestion_id: 'b', decision: 'accepted', entry: null },
        ]) as unknown,
      },
    ])
  })

  it('move on to the next open suggestion', async () => {
    const { app } = await review(...two(), suggestion('c', { confidence: 0.99 }))

    await click(card(app, 1), 'Annehmen')
    expect(active(app)).toBe(2)
    expect(document.activeElement).toBe(card(app, 2).element)

    await click(card(app, 2), 'Annehmen')
    expect(active(app)).toBe(0)

    await click(card(app, 0), 'Annehmen')
    expect(active(app)).toBe(0)
  })

  it('are sent only once and cannot be changed while they are saved', async () => {
    const { api, app } = await review(two()[0]!)
    const saving = Promise.withResolvers<Response>()
    api.intercept = ({ path }) => (path.endsWith('/review') ? saving.promise : undefined)
    await click(card(app, 0), 'Annehmen')

    await press('Enter', { ctrlKey: true })
    await press('Enter', { ctrlKey: true })
    await save(app).trigger('click')
    await press('v')

    expect(sentDecisions(api)).toHaveLength(1)
    expect(pressed(card(app, 0))).toEqual(['Annehmen'])
    expect(button(card(app, 0), 'Verwerfen').element.disabled).toBe(true)

    // Also not between the answer and the updated dictation.
    api.intercept = ({ method }) =>
      method === 'GET' ? Promise.resolve(new Response(null, { status: 502 })) : undefined
    saving.resolve(new Response(null, { status: 204 }))
    await flushPromises()
    await press('Enter', { ctrlKey: true })
    expect(sentDecisions(api)).toHaveLength(1)
  })

  it('stay if they cannot be saved, and can be sent again', async () => {
    const { api, app } = await review(two()[0]!)
    api.intercept = ({ path }) =>
      path.endsWith('/review') ? Promise.reject(new Error('connection refused')) : undefined
    await click(card(app, 0), 'Verwerfen')

    await save(app).trigger('click')
    await flushPromises()
    expect(app.get('.suggestions [role=alert]').text()).toContain('Die API ist nicht erreichbar.')
    expect(pressed(card(app, 0))).toEqual(['Verwerfen'])

    api.intercept = () => undefined
    await save(app).trigger('click')
    await flushPromises()
    expect(sentDecisions(api)).toHaveLength(2)
    expect(app.find('[role=alert]').exists()).toBe(false)
    expect(app.text()).toContain('Die Prüfung ist gespeichert.')
  })

  it('and open changes stay while another dictation is open', async () => {
    const { app } = await open(
      dictation('d', { suggestions: two() }),
      dictation('other', { suggestions: [suggestion('x')] }),
    )
    await click(card(app, 0), 'Verwerfen')
    await click(card(app, 1), 'Ändern')
    await card(app, 1).get('[name=value]').setValue('38,5')

    await select(app, 'other')
    expect(app.findAll('[aria-pressed=true]')).toEqual([])
    await select(app, 'd')

    expect(pressed(card(app, 0))).toEqual(['Verwerfen'])
    expect(card(app, 1).get<HTMLInputElement>('[name=value]').element.value).toBe('38,5')
  })

  it.each([
    ['when saving', async (app: App) => save(app).trigger('click')],
    ['with the next update', async () => vi.advanceTimersByTimeAsync(2000)],
  ])('give way to a review that was saved elsewhere: %s', async (_case, notice) => {
    const { api, app } = await review(two()[0]!)
    await click(card(app, 0), 'Annehmen')
    api.update('d', {
      reviewed_at: '2026-11-30T10:00:00Z',
      suggestions: [{ ...two()[0]!, review: { decision: 'rejected', entry: null } }],
    })

    await notice(app)
    await flushPromises()

    expect(app.get('.suggestions [role=alert]').text()).toBe(
      'Dieses Diktat wurde schon geprüft. Es gilt die bereits gespeicherte Prüfung.',
    )
    expect(card(app, 0).text()).toContain('Verworfen')
  })

  it('of a reviewed dictation are shown with the original but cannot be changed', async () => {
    const corrected: Entry = { ...medication, dose: '10' }
    const { api, app } = await open(
      dictation('d', {
        reviewed_at: '2026-11-30T10:00:00Z',
        suggestions: [
          { ...two()[0]!, review: { decision: 'changed', entry: corrected } },
          { ...two()[1]!, review: { decision: 'accepted', entry: null } },
        ],
      }),
    )

    expect(card(app, 0).text()).toContain('Geändert')
    expect(card(app, 0).text()).toContain('10 mg')
    expect(card(app, 0).text()).toMatch(/Vorschlag war:.*5 mg/)
    expect(card(app, 1).text()).toContain('Angenommen')
    expect(app.get('.suggestions').findAll('button')).toEqual([])

    card(app, 0).element.focus()
    for (const key of ['v', 'e']) await press(key)
    await press('Enter', { ctrlKey: true })
    expect(app.find('.suggestions form').exists()).toBe(false)
    expect(card(app, 0).text()).toContain('Geändert')
    expect(sentDecisions(api)).toEqual([])
  })
})

describe('changes', () => {
  async function edit(entry: Entry) {
    const opened = await review(suggestion('a', { entry }))
    await click(card(opened.app, 0), 'Ändern')
    const form = () => card(opened.app, 0).get('form')
    const apply = async () => {
      await form().trigger('submit')
      await flushPromises()
    }
    const send = async () => {
      await save(opened.app).trigger('click')
      await flushPromises()
      return sentDecisions(opened.api)
    }
    const changed = (changedEntry: Entry) => [
      { decisions: [{ suggestion_id: 'a', decision: 'changed', entry: changedEntry }] },
    ]
    return { ...opened, form, apply, send, changed }
  }

  it.each([
    ['condition', condition, ['verification_status', 'clinical_status']],
    ['medication', medication, ['status', 'dose', 'dose_unit', 'frequency', 'duration']],
    ['observation', observation, ['presence', 'value', 'unit']],
  ])('offer the labelled fields of a %s', async (_type, entry, ownNames) => {
    const { form } = await edit(entry)
    const names = ['name', 'resource_type', ...ownNames]

    const fields = form().findAll<HTMLInputElement>('input, select')
    expect(fields.map((field) => field.attributes('name'))).toEqual(names)
    expect(fields.map((field) => field.element.value)).toEqual(
      names.map((name) => (entry as unknown as Record<string, string | null>)[name] ?? ''),
    )
    for (const field of fields) expect(field.element.closest('label')?.textContent).toBeTruthy()
    expect(document.activeElement).toBe(fields[0]!.element)
  })

  it('are saved as a complete entry, with null for empty fields', async () => {
    const { app, form, apply, send, changed } = await edit(medication)
    await form().get('[name=dose]').setValue(' 10 ')
    await form().get('[name=frequency]').setValue('  ')
    await form().get('[name=status]').setValue('not-taken')
    await apply()

    expect(app.find('.suggestions form').exists()).toBe(false)
    expect(card(app, 0).text()).toContain('10 mg')
    expect(card(app, 0).text()).toMatch(/Vorschlag war:.*5 mg/)
    expect(await send()).toEqual(
      changed({ ...medication, dose: '10', frequency: null, status: 'not-taken' }),
    )
  })

  it('need a name', async () => {
    const { app, form, apply } = await edit(observation)
    await form().get('[name=name]').setValue('  ')
    await apply()

    expect(form().get('[role=alert]').text()).toBe('Der Name fehlt.')
    expect(app.text()).toContain('0 von 1 entschieden')
  })

  it('can correct the type, without keeping fields of the wrong one', async () => {
    const { app, form, apply, send, changed } = await edit({ ...condition, name: 'Blutdruck' })
    await form().get('[name=resource_type]').setValue('Observation')
    expect(form().find('[name=verification_status]').exists()).toBe(false)
    await form().get('[name=presence]').setValue('present')
    await form().get('[name=value]').setValue('145/85')
    await form().get('[name=unit]').setValue('mmHg')
    await apply()

    expect(card(app, 0).get('h3').text()).toMatch(/Befund\s*Blutdruck/)
    expect(card(app, 0).text()).toMatch(/Vorschlag war: Diagnose Blutdruck/)
    expect(await send()).toEqual(
      changed({
        resource_type: 'Observation',
        name: 'Blutdruck',
        presence: 'present',
        value: '145/85',
        unit: 'mmHg',
      }),
    )
  })

  it.each([
    ['Condition', observation, 'Die Sicherheit fehlt.'],
    ['MedicationStatement', observation, 'Die Einnahme fehlt.'],
    ['Observation', condition, 'Das Vorkommen fehlt.'],
  ])('to the type %s have no preselected status', async (type, entry, message) => {
    const { app, form, apply } = await edit(entry)
    await form().get('[name=resource_type]').setValue(type)
    await apply()

    expect(form().get('[role=alert]').text()).toBe(message)
    expect(app.text()).toContain('0 von 1 entschieden')
  })

  it('keep the values if the type is changed back', async () => {
    const { form } = await edit(medication)
    await form().get('[name=dose]').setValue('10')
    await form().get('[name=resource_type]').setValue('Observation')
    await form().get('[name=resource_type]').setValue('MedicationStatement')

    expect(form().get<HTMLInputElement>('[name=dose]').element.value).toBe('10')
    expect(form().get<HTMLSelectElement>('[name=status]').element.value).toBe('active')
  })

  it('can only replace an empty text with null', async () => {
    const { apply, send, changed } = await edit({ ...medication, dose: '' })
    await apply()

    expect(await send()).toEqual(changed({ ...medication, dose: null }))
  })

  it('must differ from the suggestion, whatever the order of its fields', async () => {
    const { name, ...fields } = observation
    const { app, form, apply } = await edit({ ...fields, name })
    await apply()

    expect(form().get('[role=alert]').text()).toContain('Es wurde nichts geändert.')
    expect(app.text()).toContain('0 von 1 entschieden')
  })

  it('remove the course of a refuted condition', async () => {
    const { form, apply, send, changed } = await edit(condition)
    await form().get('[name=verification_status]').setValue('refuted')
    expect(form().find('[name=clinical_status]').exists()).toBe(false)
    await apply()

    expect(await send()).toEqual(
      changed({ ...condition, verification_status: 'refuted', clinical_status: null }),
    )
  })

  it('need the course of a condition that is not refuted', async () => {
    const { form, apply, send, changed } = await edit({
      ...condition,
      verification_status: 'refuted',
      clinical_status: null,
    })
    await form().get('[name=verification_status]').setValue('confirmed')
    await apply()
    expect(form().get('[role=alert]').text()).toBe('Der Verlauf fehlt.')

    await form().get('[name=clinical_status]').setValue('resolved')
    await apply()
    expect(await send()).toEqual(
      changed({ ...condition, verification_status: 'confirmed', clinical_status: 'resolved' }),
    )
  })

  it.each([
    ['the button', async (form: ButtonContainer) => click(form, 'Abbrechen')],
    ['Escape', async () => press('Escape')],
  ])('can be cancelled with %s and keep the earlier decision', async (_case, cancel) => {
    const { app } = await review(suggestion('a', { entry: observation }))
    await click(card(app, 0), 'Verwerfen')
    await click(card(app, 0), 'Ändern')
    await card(app, 0).get('[name=name]').setValue('Husten')

    await cancel(card(app, 0).get('form'))

    expect(card(app, 0).get('h3').text()).toContain('Fieber')
    expect(pressed(card(app, 0))).toEqual(['Verwerfen'])
    expect(document.activeElement).toBe(card(app, 0).element)
  })

  it('must be applied or cancelled before saving, so that nothing gets lost', async () => {
    const { api, app } = await review(suggestion('a'))
    await click(card(app, 0), 'Annehmen')
    await click(card(app, 0), 'Ändern')

    expect(canSave(app)).toBe(false)
    expect(app.text()).toContain('Offene Änderungen zuerst übernehmen oder abbrechen.')
    await press('Enter', { ctrlKey: true })
    expect(sentDecisions(api)).toEqual([])
  })

  it('start from the earlier correction if a suggestion is changed again', async () => {
    const { app, form, apply } = await edit(medication)
    await form().get('[name=dose]').setValue('10')
    await apply()
    await click(card(app, 0), 'Ändern')

    expect(form().get<HTMLInputElement>('[name=dose]').element.value).toBe('10')
  })
})

describe('keyboard', () => {
  const three = () =>
    [0.5, 0.6, 0.95].map((confidence, index) =>
      suggestion(`s${index}`, { confidence, fact_check: supported(index, index + 1) }),
    )

  it('reviews and saves everything without a mouse', async () => {
    const { api, app } = await review(...three())
    // Only one suggestion can be reached with Tab, the others with the arrow keys.
    expect(cards(app).map((c) => c.attributes('tabindex'))).toEqual(['0', '-1', '-1'])
    card(app, 0).element.focus()
    await flushPromises()
    expect(active(app)).toBe(0)

    await press('ArrowUp')
    expect(active(app)).toBe(0)
    await press('ArrowDown')
    expect(active(app)).toBe(1)
    expect(document.activeElement).toBe(card(app, 1).element)
    await press('ArrowUp')

    await press('a')
    await press('V')
    expect(active(app)).toBe(2)
    await press('e')
    await card(app, 2).get('[name=value]').setValue('38,5')
    await card(app, 2).get('form').trigger('submit')
    await flushPromises()
    await press('Enter', { ctrlKey: true })

    expect(sentDecisions(api)).toEqual([
      {
        decisions: [
          { suggestion_id: 's0', decision: 'accepted', entry: null },
          { suggestion_id: 's1', decision: 'rejected', entry: null },
          { suggestion_id: 's2', decision: 'changed', entry: { ...observation, value: '38,5' } },
        ],
      },
    ])
  })

  it('jumps to the evidence when moving and again with T', async () => {
    const { app } = await review(...three())
    card(app, 0).element.focus()
    await flushPromises()
    await press('ArrowDown')
    expect(jumps()).toEqual(['P', 'a'])

    await press('t')
    expect(jumps()).toEqual(['P', 'a', 'a'])
  })

  it('does not decide if a key is held down or used with another one', async () => {
    const { app } = await review(...three())
    card(app, 0).element.focus()

    await press('a', { repeat: true })
    await press('a', { ctrlKey: true })
    await press('v', { altKey: true })
    await press('v', { metaKey: true })

    expect(app.text()).toContain('0 von 3 entschieden')
  })

  it('does not decide while typing or while a change is open', async () => {
    const { app } = await review(...three())
    card(app, 0).element.focus()
    await press('e')

    expect(document.activeElement?.getAttribute('name')).toBe('name')
    await press('a')
    await press('ArrowDown')
    expect(active(app)).toBe(0)

    card(app, 0).element.focus()
    await press('a')
    await press('v')
    expect(app.text()).toContain('0 von 3 entschieden')
    expect(card(app, 0).find('form').exists()).toBe(true)
  })

  it('does not save before everything is decided', async () => {
    const { api, app } = await review(...three())
    card(app, 0).element.focus()
    await press('a')

    await press('Enter', { ctrlKey: true })

    expect(sentDecisions(api)).toEqual([])
  })

  it('shows the shortcuts', async () => {
    const { app } = await review(...three())

    const keys = app.get('.shortcuts').findAll('kbd')
    expect(keys.map((key) => key.text())).toEqual(['↑', '↓', 'T', 'A', 'E', 'V', 'Strg+Enter'])
  })
})

it('covers the whole way from a new dictation to the saved review', async () => {
  const api = new FakeApi([])
  const app = mountPages('/neu')
  await flushPromises()

  await app.get('textarea').setValue('Ramipril 5 mg, kein Fieber.')
  await app.get('input[type=checkbox]').setValue(true)
  await app.get('form').trigger('submit')
  await flushPromises()
  await app.get('nav a[href="/diktate/new"]').trigger('click')
  await flushPromises()
  expect(app.get('.suggestions').text()).toContain('Das Diktat wartet auf die Extraktion.')

  api.update('new', {
    status: 'ready',
    suggestions: [
      suggestion('a', { entry: medication, confidence: 0.5, fact_check: supported(0, 13) }),
      suggestion('b', { entry: observation, confidence: 0.95, fact_check: supported(15, 26) }),
    ],
  })
  await vi.advanceTimersByTimeAsync(2000)
  await flushPromises()
  expect(app.findAll('mark').map((m) => m.text())).toEqual(['Ramipril 5 mg', 'kein Fieber'])

  await click(card(app, 0), 'Annehmen')
  await click(card(app, 1), 'Verwerfen')
  await save(app).trigger('click')
  await flushPromises()

  expect(app.text()).toContain('Die Prüfung ist gespeichert.')
  expect(card(app, 0).text()).toContain('Angenommen')
  expect(card(app, 1).text()).toContain('Verworfen')
  expect(app.get('.suggestions').findAll('button')).toEqual([])

  await app.goTo('/')
  expect(app.get('nav li').text()).toContain('gegengezeichnet')
})
