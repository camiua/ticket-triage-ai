type HealthResponse = {
  status: string
}

export async function getApiStatus(): Promise<string> {
  const response = await fetch('/api/health')
  if (!response.ok) {
    throw new Error(`Error al consultar la API: ${response.status}`)
  }
  const data: HealthResponse = await response.json()
  return data.status
}
