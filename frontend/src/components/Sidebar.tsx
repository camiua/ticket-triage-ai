import { PAGES, type Page } from '../pages'

type SidebarProps = {
  current: Page
  onNavigate: (page: Page) => void
}

export function Sidebar({ current, onNavigate }: SidebarProps) {
  return (
    <nav className="sidebar" aria-label="Main">
      <span className="wordmark">TriageAI</span>
      {PAGES.map((page) => (
        <button
          key={page.id}
          type="button"
          className={page.id === current ? 'nav-item active' : 'nav-item'}
          aria-current={page.id === current ? 'page' : undefined}
          onClick={() => onNavigate(page.id)}
        >
          {page.label}
        </button>
      ))}
      <p className="sidebar-foot">AI-assisted ticket triage</p>
    </nav>
  )
}
