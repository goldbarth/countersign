import { enableAutoUnmount } from '@vue/test-utils'
import { afterEach, expect, it, vi } from 'vitest'
import { mountPages } from './page-test-utils'

enableAutoUnmount(afterEach)
afterEach(() => vi.unstubAllGlobals())

it('shows the project name as the main heading', () => {
  expect(mountPages().get('h1').text()).toBe('Countersign')
})
