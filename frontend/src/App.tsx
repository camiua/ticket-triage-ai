import { useState } from 'react'
import { Sidebar } from './components/Sidebar'
import { PAGES, type Page } from './pages'
import { ClassifyPage } from './pages/ClassifyPage'
import { InboxPage } from './pages/InboxPage'
import './App.css'

/** Marco de la aplicación: barra lateral y la pantalla elegida. */
function App() {
  const [page, setPage] = useState<Page>('inbox')
  /** Tickets esperando, para el contador de la barra lateral. */
  const [waitingCount, setWaitingCount] = useState<number | null>(null)
  const title = PAGES.find((item) => item.id === page)?.label

  return (
    <div className="shell">
      <Sidebar
        current={page}
        onNavigate={setPage}
        waitingCount={waitingCount}
      />
      {/* El Inbox no se desmonta al cambiar de pantalla, solo se oculta:
          así conserva el ticket abierto y el resumen de la sesión. */}
      <InboxPage hidden={page !== 'inbox'} onWaitingChange={setWaitingCount} />
      {page === 'models' ? (
        <ClassifyPage />
      ) : page !== 'inbox' ? (
        <main className="page-placeholder">
          <h1>{title}</h1>
          <p>In progress.</p>
        </main>
      ) : null}
    </div>
  )
}

export default App
