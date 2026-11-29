// The UI package of the dashboard (docs/adr/ADR-0006.md rule 5, rule 9 of
// the contract of rbe/orgme-contract). OrgMe imports "dashboard/ui". The
// consumer provides react, react-dom, and @rbe/orgme-ui, and imports
// "@rbe/orgme-ui/styles.css" once at the entry of its app.
import type { ComponentType } from 'react'
import type { NavGroup } from '@rbe/orgme-ui'
import { BoardPage } from '../BoardPage'
import '../styles.css'

export type { BoardPageProps } from '../BoardPage'
export { BoardPage }

/** A page of the UI package. `path` is relative to the place where the shell mounts the package. */
export type UiRoute = {
  path: string
  Page: ComponentType<{ apiBase: string }>
}

/** The pages of the dashboard. */
export const routes: UiRoute[] = [{ path: '', Page: BoardPage }]

/** The group of the dashboard in the sidebar. Each href is relative to the mount place, as each route path is. */
export const navGroup: NavGroup = {
  id: 'dashboard',
  title: 'Dashboard',
  items: [{ id: 'dashboard-board', label: 'Board', href: '' }],
}
