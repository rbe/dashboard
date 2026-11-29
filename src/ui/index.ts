// The UI package of the dashboard (docs/adr/ADR-0006.md rule 5, rule 9 of
// the contract of rbe/orgme-contract). OrgMe imports "dashboard/ui". The
// consumer provides react, react-dom, @rbe/orgme-contract, and
// @rbe/orgme-ui. The package loads the colour variables of @rbe/orgme-ui.
// The fonts come with "@rbe/orgme-ui/styles.css" of the consumer.
import type { SubsystemNavGroup, SubsystemRoute, SubsystemUiPackage } from '@rbe/orgme-contract'
import { BoardPage } from '../BoardPage'
import '@rbe/orgme-ui/tokens.css'
import '../styles.css'

export type { BoardPageProps } from '../BoardPage'
export { BoardPage }

/** The pages of the dashboard. */
export const routes: SubsystemRoute[] = [{ path: '', Page: BoardPage }]

/** The group of the dashboard in the sidebar. Each href is relative to the mount place, as each route path is. */
export const navGroup: SubsystemNavGroup = {
  id: 'dashboard',
  title: 'Dashboard',
  items: [{ id: 'dashboard-board', label: 'Board', href: '' }],
}

/** The whole package, for a shell that takes the exports as one value. */
export const dashboardUi: SubsystemUiPackage = { navGroup, routes }
