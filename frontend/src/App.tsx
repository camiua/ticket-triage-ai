import { useEffect, useState } from 'react'
import { getApiStatus } from './api/client'
import './App.css'

function App() {
  const [status, setStatus] = useState('cargando')

  useEffect(() => {
    getApiStatus()
      .then(setStatus)
      .catch(() => setStatus('error'))
  }, [])

  return <p>API: {status}</p>
}

export default App
