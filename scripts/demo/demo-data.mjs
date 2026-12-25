import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
import { createStore } from '../../server/dashboard-api.mjs'
import { SUBSYSTEM_NAME, subsystemBoardFile } from '../../server/subsystem.mjs'
import { prepareDemoFolder, runDemoData } from './demo-folder.mjs'

const HERE = path.dirname(fileURLToPath(import.meta.url))
const BOARD = path.join(HERE, 'board.md')
const BOOKMARKS = path.join(HERE, 'lesezeichen.html')

/** Writes the invented board and a bookmark file to import into the folder `demo`. */
export function writeDemoData(demo) {
  const { dataFolder, toImport } = prepareDemoFolder(demo, SUBSYSTEM_NAME)
  createStore(subsystemBoardFile(dataFolder)).write(fs.readFileSync(BOARD, 'utf8'))
  fs.copyFileSync(BOOKMARKS, path.join(toImport, 'lesezeichen.html'))
  return 'dashboard has a board and a bookmark file to import.'
}

if (process.argv[1] === fileURLToPath(import.meta.url)) runDemoData(writeDemoData, process.argv[2])
