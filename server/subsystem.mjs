import crypto from 'node:crypto'
import fs from 'node:fs'
import path from 'node:path'

// The dashboard as a subsystem of OrgMe (docs/adr/ADR-0006.md).

export const SUBSYSTEM_NAME = 'dashboard'
export const SUBSYSTEM_PORT = 4173
export const CONTRACT_VERSION = 4
export const BOARD_FILE_NAME = 'dashboard.md'

const TOKEN_PATTERN = /^[0-9a-f]{64}$/

/**
 * Reads the folder that OrgMe gives the dashboard in its pod.
 * Returns null when the dashboard runs on its own.
 */
export function subsystemFolder(env = process.env) {
  const dir = env.ORGME_SUBSYSTEM_DIR
  return dir ? path.resolve(dir) : null
}

/** Returns the board file inside the subsystem folder. */
export function subsystemBoardFile(dir) {
  return path.join(dir, BOARD_FILE_NAME)
}

/** Returns the certificate file inside the subsystem folder (rule 12 of the contract). */
export function subsystemCertFile(dir) {
  return path.join(dir, 'tls', 'cert.pem')
}

/** Returns the private key file inside the subsystem folder (rule 12 of the contract). */
export function subsystemKeyFile(dir) {
  return path.join(dir, 'tls', 'key.pem')
}

function newToken() {
  return crypto.randomBytes(32).toString('hex')
}

function assertOwnerOnly(file, stat) {
  if ((stat.mode & 0o077) !== 0) {
    throw new Error(`Token file ${file} must have mode 0600: other users can read or write it`)
  }
  if (typeof process.getuid === 'function' && stat.uid !== process.getuid()) {
    throw new Error(`Token file ${file} must belong to the user that runs the dashboard and have mode 0600`)
  }
}

function writeNewToken(file) {
  fs.mkdirSync(path.dirname(file), { recursive: true, mode: 0o700 })
  const token = newToken()
  fs.writeFileSync(file, `${token}\n`, { encoding: 'utf8', mode: 0o600, flag: 'wx' })
  return token
}

/**
 * Returns the token of the file that ORGME_TOKEN_FILE names, or null when
 * the variable is not set (rule 5 of the contract). Writes a new token when
 * the file is missing. Throws when other users can read or write the file.
 */
export function loadToken(env = process.env) {
  const file = env.ORGME_TOKEN_FILE
  if (!file) return null
  const resolved = path.resolve(file)
  let stat
  try {
    stat = fs.statSync(resolved)
  } catch (error) {
    if (error.code !== 'ENOENT') throw error
    return { token: writeNewToken(resolved), file: resolved, wrote: true }
  }
  assertOwnerOnly(resolved, stat)
  const token = fs.readFileSync(resolved, 'utf8').replace(/\n$/, '')
  if (!TOKEN_PATTERN.test(token)) {
    throw new Error(`Token file ${resolved} must hold 64 lower-case hexadecimal characters`)
  }
  return { token, file: resolved, wrote: false }
}

/** True when the request carries `Authorization: Bearer <token>`. */
export function hasBearerToken(header, token) {
  if (typeof header !== 'string' || !header.startsWith('Bearer ')) return false
  const given = Buffer.from(header.slice('Bearer '.length), 'utf8')
  const expected = Buffer.from(token, 'utf8')
  if (given.length !== expected.length) {
    crypto.timingSafeEqual(expected, expected)
    return false
  }
  return crypto.timingSafeEqual(given, expected)
}

/** The body of `GET /health` (rule 2 of the contract). */
export function healthBody(version) {
  return { name: SUBSYSTEM_NAME, version, contract: CONTRACT_VERSION }
}

/** Reads the version of package.json beside the server folder. */
export function packageVersion(packageFile = new URL('../package.json', import.meta.url)) {
  const { version } = JSON.parse(fs.readFileSync(packageFile, 'utf8'))
  if (typeof version !== 'string' || !version) throw new Error('package.json has no version')
  return version
}
