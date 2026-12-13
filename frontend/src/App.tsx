import { Suspense, lazy, useEffect, useState } from 'react'
import { Sidebar } from './components/Sidebar'
import { preloadMetrics } from './api/metrics'
import { PAGES, type Page } from './pages'
import { ActivityPage } from './pages/ActivityPage'
import { InboxPage } from './pages/InboxPage'
import './App.css'

// Model quality usa Nivo (gráficos, ~350 kB): va en un archivo aparte para
// que el Inbox arranque rápido, y se descarga en segundo plano al abrir la app.
const loadModelsPage = () => import('./pages/ModelsPage')
const ModelsPage = lazy(() =>
  loadModelsPage().then((module) => ({ default: module.ModelsPage })),
)

/** Marco de la aplicación: barra lateral y la pantalla elegida. */
function App() {
  const [page, setPage] = useState<Page>('inbox')
  /** Tickets esperando, para el contador de la barra lateral. */
  const [waitingCount, setWaitingCount] = useState<number | null>(null)
  /** Model quality se monta (oculta) en cuanto su código está listo. */
  const [modelsOpened, setModelsOpened] = useState(false)
  const title = PAGES.find((item) => item.id === page)?.label

  // Descarga Model quality y sus datos en segundo plano y la monta oculta:
  // al pulsarla solo hay que mostrarla (React tarda en enseñar por primera
  // vez una página cargada con lazy, aunque el código ya haya llegado).
  useEffect(() => {
    preloadMetrics()
    loadModelsPage().then(
      () => setModelsOpened(true),
      () => {
        // Si no se pudo descargar, se intentará al abrir Model quality.
      },
    )
  }, [])

  function navigate(next: Page) {
    setPage(next)
    if (next === 'models') setModelsOpened(true)
  }

  return (
    <div className="shell">
      <Sidebar
        current={page}
        onNavigate={navigate}
        waitingCount={waitingCount}
      />
      {/* El Inbox no se desmonta al cambiar de pantalla, solo se oculta:
          así conserva el ticket abierto y el resumen de la sesión. */}
      <InboxPage hidden={page !== 'inbox'} onWaitingChange={setWaitingCount} />
      {/* Model quality tampoco se desmonta: sus datos no cambian, así que al
          volver aparece al instante, sin pedirlos otra vez. */}
      {modelsOpened && (
        <div className="page-slot" hidden={page !== 'models'}>
          <Suspense
            fallback={<main className="models-page" aria-busy="true" />}
          >
            <ModelsPage />
          </Suspense>
        </div>
      )}
      {/* My activity sí se crea cada vez: sus datos cambian con cada decisión. */}
      {page === 'activity' && <ActivityPage onNavigate={navigate} />}
      {page === 'settings' ? (
        <main className="page-placeholder">
          <h1>{title}</h1>
          <p>In progress.</p>
        </main>
      ) : null}
    </div>
  )
}

export default App
