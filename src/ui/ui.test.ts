// id: ADR-0006
import { afterEach, describe, expect, it, vi } from 'vitest'
import { dashboardUrl, loadDashboard, saveDashboard } from '../api'
import { BoardPage, navGroup, routes } from './index'

describe('UI package of the dashboard', () => {
  afterEach(() => {
    vi.unstubAllGlobals()
  })

  it('exports the board as its one route and one group for the sidebar', () => {
    expect(routes).toEqual([{ path: '', Page: BoardPage }])
    expect(navGroup).toEqual({
      id: 'dashboard',
      title: 'Dashboard',
      items: [{ id: 'dashboard-board', label: 'Board', href: '' }],
    })
  })

  it('calls the API under apiBase and never at a fixed origin', async () => {
    expect(dashboardUrl('')).toBe('/api/dashboard')
    expect(dashboardUrl('/api/subsystems/dashboard/')).toBe('/api/subsystems/dashboard/api/dashboard')
    const fetchMock = vi.fn<(input: string) => Promise<Response>>(
      async () => new Response(JSON.stringify({ path: '/data/dashboard.md', markdown: '' })),
    )
    vi.stubGlobal('fetch', fetchMock)
    await loadDashboard('/api/subsystems/dashboard')
    await saveDashboard('/api/subsystems/dashboard', '# Links\n')
    expect(fetchMock.mock.calls.map((call) => call[0])).toEqual([
      '/api/subsystems/dashboard/api/dashboard',
      '/api/subsystems/dashboard/api/dashboard',
    ])
  })
})
