import { useState } from 'react'
import { Sidebar } from './components/Sidebar'
import { PAGES, type Page } from './pages'
import { ClassifyPage } from './pages/ClassifyPage'
import { InboxPage } from './pages/InboxPage'
import './App.css'

/** Marco de la aplicación: barra lateral y la pantalla elegida. */
function App() {
  const [page, setPage] = useState<Page>('inbox')
  const title = PAGES.find((item) => item.id === page)?.label

  return (
    <div className="shell">
      <Sidebar current={page} onNavigate={setPage} />
      {page === 'inbox' ? (
        <InboxPage />
      ) : page === 'models' ? (
        <ClassifyPage />
      ) : (
        <main className="page-placeholder">
          <h1>{title}</h1>
          <p>In progress.</p>
        </main>
      )}
    </div>
  )
}

export default App
