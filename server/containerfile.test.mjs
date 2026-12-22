// id: ADR-0003
import { readFileSync } from 'node:fs'
import { describe, expect, it } from 'vitest'

const lines = readFileSync(new URL('../Containerfile', import.meta.url), 'utf8').split('\n')
const starting = (word) => lines.filter((line) => line.startsWith(`${word} `))

describe('container image', () => {
  it('copies only the tested build output into one stage and compiles nothing', () => {
    expect(starting('FROM')).toHaveLength(1)
    expect(starting('COPY')).toEqual(['COPY dist/ ./'])
    expect(starting('RUN')).toEqual([])
  })

  it('binds the server to all addresses of the container', () => {
    expect(starting('CMD')).toEqual(['CMD ["--host", "0.0.0.0"]'])
  })
})
