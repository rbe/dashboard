import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { Shell, Sidebar } from '@rbe/orgme-ui'
import '@rbe/orgme-ui/styles.css'
import { BoardPage, navGroup } from './ui'

// The own application of the dashboard: the bar of the design package with
// only the dashboard group (ADR-0026 decision 6 of rbe/finanzdesk), and the
// board on its own origin.
const standaloneGroup = {
  ...navGroup,
  items: navGroup.items.map((item) => ({ ...item, href: `/${item.href}` })),
}

const root = document.getElementById('root')
if (!root) throw new Error('Missing #root')
document.title = navGroup.title
createRoot(root).render(
  <StrictMode>
    <Shell
      title={navGroup.title}
      sidebar={() => <Sidebar brand="Dashboard" groups={[standaloneGroup]} currentId="dashboard-board" />}
    >
      <BoardPage apiBase="" />
    </Shell>
  </StrictMode>,
)
