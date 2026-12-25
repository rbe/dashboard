// @vitest-environment happy-dom
// id: ADR-0006
import fs from 'node:fs'
import os from 'node:os'
import path from 'node:path'
import { afterEach, beforeEach, describe, expect, it } from 'vitest'
import { importBookmarks } from '../../src/bookmarks'
import { parseDashboard, serializeDashboard } from '../../src/markdown'
import { writeDemoData } from './demo-data.mjs'
import { DEMO_MARKER_FILE, NotADemoFolderError } from './demo-folder.mjs'

let demo
const board = () => path.join(demo, 'orgme', 'dashboard', 'dashboard.md')
const systems = () => parseDashboard(fs.readFileSync(board(), 'utf8'))

beforeEach(() => {
  demo = fs.mkdtempSync(path.join(os.tmpdir(), 'dashboard-demo-'))
  writeDemoData(demo)
})

afterEach(() => fs.rmSync(demo, { recursive: true, force: true }))

describe('the demo board', () => {
  it('keeps every system and link when the page saves it', () => {
    expect(systems()).toHaveLength(10)
    expect(parseDashboard(serializeDashboard(systems()))).toEqual(systems())
  })

  it('has pinned systems, several subjects, and a system without a link', () => {
    expect(systems().filter((system) => system.pinned)).toHaveLength(2)
    expect(new Set(systems().map((system) => system.subject)).size).toBe(4)
    expect(systems().some((system) => system.links.length === 0)).toBe(true)
  })

  it('links only to names and addresses that are reserved for examples', () => {
    for (const { href } of systems().flatMap((system) => system.links)) {
      expect(new URL(href).hostname).toMatch(/(^|\.)example\.com$|^192\.0\.2\.1$/)
    }
  })
})

describe('the bookmark file to import', () => {
  it('brings three new links and one that the board has', () => {
    const html = fs.readFileSync(path.join(demo, 'to-import', 'dashboard', 'lesezeichen.html'), 'utf8')
    expect(importBookmarks(html, systems())).toMatchObject({ found: 4, added: 3, skipped: 1 })
  })
})

describe('the demo folder', () => {
  it('loses the changes of the board and keeps the files of other programs', () => {
    const journal = path.join(demo, 'orgme', 'journal.md')
    fs.writeFileSync(journal, 'OrgMe')
    fs.writeFileSync(board(), '')
    writeDemoData(demo)
    expect(systems()).toHaveLength(10)
    expect(fs.existsSync(journal)).toBe(true)
  })

  it('stays unchanged when it has files and no marker', () => {
    fs.rmSync(path.join(demo, DEMO_MARKER_FILE))
    fs.writeFileSync(board(), 'mine')
    expect(() => writeDemoData(demo)).toThrow(NotADemoFolderError)
    expect(fs.readFileSync(board(), 'utf8')).toBe('mine')
  })
})
