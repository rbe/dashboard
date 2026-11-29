export type DashboardFile = {
  path: string
  markdown: string
}

/** The URL of the board route under apiBase, the start of the URL of the dashboard API. */
export function dashboardUrl(apiBase: string): string {
  return `${apiBase.replace(/\/+$/, '')}/api/dashboard`
}

export async function loadDashboard(apiBase: string): Promise<DashboardFile> {
  const response = await fetch(dashboardUrl(apiBase))
  if (!response.ok) throw new Error('load-failed')
  return response.json() as Promise<DashboardFile>
}

export async function saveDashboard(apiBase: string, markdown: string): Promise<void> {
  const response = await fetch(dashboardUrl(apiBase), {
    method: 'PUT',
    headers: { 'content-type': 'application/json' },
    body: JSON.stringify({ markdown }),
  })
  if (!response.ok) throw new Error('save-failed')
}
