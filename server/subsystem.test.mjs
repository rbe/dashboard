// id: ADR-0006
import { X509Certificate } from 'node:crypto'
import { chmodSync, mkdirSync, mkdtempSync, readFileSync, rmSync, statSync, writeFileSync } from 'node:fs'
import https from 'node:https'
import { tmpdir } from 'node:os'
import path from 'node:path'
import { afterEach, beforeEach, describe, expect, it } from 'vitest'
import { applySubsystemFolder, parseDashboardArgs } from './cli.mjs'
import { createStore } from './dashboard-api.mjs'
import { startServer } from './server.mjs'
import { hasBearerToken, healthBody, loadToken, packageVersion } from './subsystem.mjs'
import { ensureServerCertificate } from './tls-cert.mjs'

const TOKEN = 'a'.repeat(64)

function request(port, ca, { method = 'GET', pathname = '/', headers = {}, body } = {}) {
  return new Promise((resolve, reject) => {
    const req = https.request({ host: '127.0.0.1', port, path: pathname, method, headers, ca }, (res) => {
      const chunks = []
      res.on('data', (chunk) => chunks.push(chunk))
      res.on('end', () =>
        resolve({ status: res.statusCode, headers: res.headers, body: Buffer.concat(chunks).toString('utf8') }),
      )
    })
    req.on('error', reject)
    req.end(body)
  })
}

describe('dashboard as a subsystem of OrgMe', () => {
  let dir

  beforeEach(() => {
    dir = mkdtempSync(path.join(tmpdir(), 'dashboard-subsystem-'))
  })

  afterEach(() => {
    rmSync(dir, { recursive: true, force: true })
  })

  it('writes a new token file with mode 0600 when the file is missing', () => {
    const file = path.join(dir, 'token')
    const loaded = loadToken({ ORGME_TOKEN_FILE: file })
    expect(loaded.wrote).toBe(true)
    expect(loaded.token).toMatch(/^[0-9a-f]{64}$/)
    expect(readFileSync(file, 'utf8')).toBe(`${loaded.token}\n`)
    expect(statSync(file).mode & 0o777).toBe(0o600)
    expect(loadToken({ ORGME_TOKEN_FILE: file })).toEqual({ token: loaded.token, file, wrote: false })
  })

  it('runs without a token when ORGME_TOKEN_FILE is not set', () => {
    expect(loadToken({})).toBeNull()
  })

  it('refuses a token file that other users can read', () => {
    const file = path.join(dir, 'token')
    writeFileSync(file, `${TOKEN}\n`)
    chmodSync(file, 0o644)
    expect(() => loadToken({ ORGME_TOKEN_FILE: file })).toThrow(/must have mode 0600/)
  })

  it('refuses a token file that holds no token', () => {
    const file = path.join(dir, 'token')
    writeFileSync(file, 'short\n', { mode: 0o600 })
    expect(() => loadToken({ ORGME_TOKEN_FILE: file })).toThrow(/64 lower-case hexadecimal/)
  })

  it('accepts only the exact bearer token', () => {
    expect(hasBearerToken(`Bearer ${TOKEN}`, TOKEN)).toBe(true)
    expect(hasBearerToken(`Bearer ${'b'.repeat(64)}`, TOKEN)).toBe(false)
    expect(hasBearerToken('Bearer short', TOKEN)).toBe(false)
    expect(hasBearerToken(TOKEN, TOKEN)).toBe(false)
    expect(hasBearerToken(undefined, TOKEN)).toBe(false)
  })

  it('takes the board file, the loopback address, the fixed port, and the certificate files from ORGME_SUBSYSTEM_DIR', () => {
    const env = {
      ORGME_SUBSYSTEM_DIR: dir,
      PORT: '9999',
      DASHBOARD_FILE: '/elsewhere.md',
      DASHBOARD_TLS_CERT: '/elsewhere/cert.pem',
      DASHBOARD_TLS_KEY: '/elsewhere/key.pem',
    }
    const options = applySubsystemFolder(parseDashboardArgs(['--host', '0.0.0.0', '--port', '1234'], env), env)
    expect(options).toMatchObject({
      host: '127.0.0.1',
      port: 4173,
      file: path.join(dir, 'dashboard.md'),
      cert: path.join(dir, 'tls', 'cert.pem'),
      key: path.join(dir, 'tls', 'key.pem'),
    })
  })

  it('keeps the flags without ORGME_SUBSYSTEM_DIR', () => {
    const options = applySubsystemFolder(parseDashboardArgs(['--host', '0.0.0.0', '--port', '1234'], {}), {})
    expect(options).toMatchObject({ host: '0.0.0.0', port: 1234 })
  })

  it('writes a certificate for 127.0.0.1 and localhost and a key with mode 0600 in the folder', () => {
    const certPath = path.join(dir, 'tls', 'cert.pem')
    const keyPath = path.join(dir, 'tls', 'key.pem')
    const pair = ensureServerCertificate({ certPath, keyPath })
    expect(pair.wrote).toBe(true)
    expect(statSync(keyPath).mode & 0o777).toBe(0o600)
    const certificate = new X509Certificate(readFileSync(certPath))
    expect(certificate.subjectAltName).toContain('DNS:localhost')
    expect(certificate.subjectAltName).toContain('IP Address:127.0.0.1')
  })

  it('answers GET /health with the name, the version of package.json, and contract 3', () => {
    const version = packageVersion()
    expect(healthBody(version)).toEqual({ name: 'dashboard', version, contract: 3 })
  })

  it('refuses every route without the token and serves them with it', async () => {
    const folder = path.join(dir, 'dashboard')
    mkdirSync(folder)
    const store = createStore(path.join(folder, 'dashboard.md'))
    const pair = ensureServerCertificate({
      certPath: path.join(folder, 'tls', 'cert.pem'),
      keyPath: path.join(folder, 'tls', 'key.pem'),
    })
    const server = await startServer({
      host: '127.0.0.1',
      port: 0,
      cert: pair.cert,
      key: pair.key,
      token: TOKEN,
      version: '1.2.3',
      store,
      readAsset: (rel) => (rel === 'index.html' ? Buffer.from('<div id="root"></div>') : null),
    })
    const { port } = server.address()
    const auth = { authorization: `Bearer ${TOKEN}` }
    try {
      for (const pathname of ['/health', '/api/dashboard', '/']) {
        const refused = await request(port, pair.cert, { pathname })
        expect(refused.status).toBe(401)
        expect(refused.headers['www-authenticate']).toBe('Bearer')
        expect(JSON.parse(refused.body)).toEqual({ error: 'unauthorized' })
        expect(refused.body).not.toContain(TOKEN)
      }

      const health = await request(port, pair.cert, { pathname: '/health', headers: auth })
      expect(health.status).toBe(200)
      expect(JSON.parse(health.body)).toEqual({ name: 'dashboard', version: '1.2.3', contract: 3 })

      const saved = await request(port, pair.cert, {
        method: 'PUT',
        pathname: '/api/dashboard',
        headers: { ...auth, 'content-type': 'application/json' },
        body: JSON.stringify({ markdown: '# Links\n' }),
      })
      expect(saved.status).toBe(200)
      expect(readFileSync(path.join(folder, 'dashboard.md'), 'utf8')).toBe('# Links\n')

      const page = await request(port, pair.cert, { pathname: '/', headers: auth })
      expect(page.status).toBe(200)
    } finally {
      await new Promise((resolve) => server.close(resolve))
    }
  })

  it('answers the JSON error body for a missing page and a wrong method on /health', async () => {
    const pair = ensureServerCertificate({
      certPath: path.join(dir, 'tls', 'cert.pem'),
      keyPath: path.join(dir, 'tls', 'key.pem'),
    })
    const server = await startServer({
      host: '127.0.0.1',
      port: 0,
      cert: pair.cert,
      key: pair.key,
      store: createStore(path.join(dir, 'dashboard.md')),
      readAsset: () => null,
    })
    const { port } = server.address()
    try {
      const missing = await request(port, pair.cert, { pathname: '/nothing' })
      expect(missing.status).toBe(404)
      expect(JSON.parse(missing.body)).toEqual({ error: 'not-found' })
      const wrong = await request(port, pair.cert, { method: 'POST', pathname: '/health' })
      expect(wrong.status).toBe(405)
      expect(JSON.parse(wrong.body)).toEqual({ error: 'method' })
    } finally {
      await new Promise((resolve) => server.close(resolve))
    }
  })
})
