/// <reference types="vite/client" />

import { mount } from '@vue/test-utils'
import { expect, it } from 'vitest'
import DefaultLayout from '../app/layouts/default.vue'
import wordmark from '../../docs/assets/wordmark/countersign-wordmark-on-light.svg'

it('shows the exact data notice and model name in the notice bar', () => {
  const bar = mount(DefaultLayout).get('.notice-bar')

  expect(bar.findAll('span').map((item) => item.text())).toEqual([
    'Synthetische Daten · nicht für den klinischen Einsatz · keine echten Patientendaten eingeben',
    'qwen3.8:27b · lokal über Ollama',
  ])
})

it('shows the Countersign wordmark from the documentation assets in the header', () => {
  const heading = mount(DefaultLayout).get('header h1')
  const image = heading.get('img')

  expect(heading.text()).toBe('Countersign')
  expect(image.attributes('src')).toBe(wordmark)
  expect(image.attributes('alt')).toBe('Countersign')
})
