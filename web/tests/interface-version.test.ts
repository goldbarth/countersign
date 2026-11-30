// @vitest-environment node
import { mkdirSync, mkdtempSync, renameSync, rmSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { afterEach, beforeEach, expect, it } from 'vitest'
import { interfaceVersion } from '../interface-version'

let directory: string

beforeEach(() => {
  directory = mkdtempSync(join(tmpdir(), 'interface-version-'))
  mkdirSync(join(directory, 'components'))
  writeFileSync(join(directory, 'app.vue'), 'app')
  writeFileSync(join(directory, 'components', 'Card.vue'), 'card')
})
afterEach(() => rmSync(directory, { recursive: true }))

it('stays the same as long as no file changes', () => {
  const version = interfaceVersion(directory)

  expect(version).toMatch(/^[0-9a-f]{12}$/)
  writeFileSync(join(directory, 'app.vue'), 'app')
  expect(interfaceVersion(directory)).toBe(version)
})

it.each([
  ['changed', () => writeFileSync(join(directory, 'components', 'Card.vue'), 'new design')],
  ['added', () => writeFileSync(join(directory, 'new.vue'), '')],
  ['renamed', () => renameSync(join(directory, 'app.vue'), join(directory, 'main.vue'))],
])('is another one if a file is %s', (_case, change) => {
  const version = interfaceVersion(directory)

  change()

  expect(interfaceVersion(directory)).not.toBe(version)
})
