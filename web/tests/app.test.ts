import { mount } from '@vue/test-utils'
import { expect, it } from 'vitest'
import App from '../app/app.vue'

it('shows the project name as the main heading', () => {
  expect(mount(App).get('h1').text()).toBe('Countersign')
})
