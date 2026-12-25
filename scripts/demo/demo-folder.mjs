import fs from 'node:fs'
import path from 'node:path'

// The demo folder of OrgMe and its subsystems (docs/adr/ADR-0006.md). The
// other repositories read and write the same marker file.

export const DEMO_MARKER_FILE = '.demo-data'

export class NotADemoFolderError extends Error {}

function emptied(folder) {
  fs.rmSync(folder, { recursive: true, force: true })
  fs.mkdirSync(folder, { recursive: true })
  return folder
}

/**
 * Empties the two parts of the demo folder that belong to the subsystem `name`.
 * A folder that has files and no marker can hold data of the owner. It stays unchanged.
 */
export function prepareDemoFolder(demo, name) {
  const marker = path.join(demo, DEMO_MARKER_FILE)
  if (fs.existsSync(demo) && fs.readdirSync(demo).length > 0 && !fs.existsSync(marker)) {
    throw new NotADemoFolderError(`${demo} has files and no ${DEMO_MARKER_FILE}. It stays unchanged.`)
  }
  fs.mkdirSync(demo, { recursive: true })
  if (!fs.existsSync(marker)) fs.writeFileSync(marker, '')
  return {
    dataFolder: emptied(path.join(demo, 'orgme', name)),
    toImport: emptied(path.join(demo, 'to-import', name)),
  }
}

/** Runs `write` for `make demo-data`. A folder that is not a demo folder ends with status 1. */
export function runDemoData(write, demo) {
  if (!demo) {
    console.error('demo-data: the folder is missing.')
    process.exit(2)
  }
  try {
    console.log(`demo-data: ${write(path.resolve(demo))}`)
  } catch (error) {
    if (!(error instanceof NotADemoFolderError)) throw error
    console.error(`demo-data: ${error.message}`)
    process.exit(1)
  }
}
