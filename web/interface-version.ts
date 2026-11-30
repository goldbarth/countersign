import { createHash } from 'node:crypto'
import { readdirSync, readFileSync } from 'node:fs'
import { join } from 'node:path'

/**
 * A checksum of all files in the directory. Unlike a commit, it also tells apart
 * changes that are not committed yet.
 */
export function interfaceVersion(directory: string): string {
  const hash = createHash('sha256')
  const files = readdirSync(directory, { recursive: true, withFileTypes: true })
    .filter((file) => file.isFile())
    .map((file) => join(file.parentPath, file.name))
    .sort()
  for (const file of files) {
    // With separators and lengths, so that moved content cannot give the same checksum.
    const content = readFileSync(file)
    hash.update(`${file.slice(directory.length)}\0${content.length}\0`).update(content)
  }
  return hash.digest('hex').slice(0, 12)
}
