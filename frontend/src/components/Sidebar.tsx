import { PAGES, type Page } from '../pages'

type SidebarProps = {
  current: Page
  onNavigate: (page: Page) => void
  /** Tickets esperando en el Inbox; no se muestra si es 0 o desconocido. */
  waitingCount?: number | null
}

const SHORTCUTS = [
  { keys: ['↵'], label: 'Confirm route' },
  { keys: ['E'], label: 'Correct' },
  { keys: ['J', 'K'], label: 'Next · previous' },
]

export function Sidebar({ current, onNavigate, waitingCount }: SidebarProps) {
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
          {page.id === 'inbox' && !!waitingCount && (
            <span className="nav-count"> {waitingCount}</span>
          )}
        </button>
      ))}

      {/* Estado de la IA (T-3.2): AI suggestions online · modelo · respaldo. */}

      <section className="shortcuts" aria-labelledby="shortcuts-title">
        <h2 id="shortcuts-title">Shortcuts</h2>
        <ul>
          {SHORTCUTS.map((shortcut) => (
            <li key={shortcut.label}>
              {shortcut.keys.map((key) => (
                <kbd key={key}>{key}</kbd>
              ))}{' '}
              {shortcut.label}
            </li>
          ))}
        </ul>
      </section>

      <p className="sidebar-foot">AI-assisted ticket triage</p>
    </nav>
  )
}
