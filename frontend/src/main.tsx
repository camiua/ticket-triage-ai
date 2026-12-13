import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import '@fontsource/instrument-sans/400.css'
import '@fontsource/instrument-sans/500.css'
import '@fontsource/instrument-sans/600.css'
import './index.css'
import App from './App.tsx'
import { LoadingGate } from './components/LoadingGate'

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <LoadingGate>
      <App />
    </LoadingGate>
  </StrictMode>,
)
