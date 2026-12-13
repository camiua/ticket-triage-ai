import { ResponsiveHeatMap } from '@nivo/heatmap'

type ConfusionHeatmapProps = {
  labels: string[]
  /** Filas: valor real. Columnas: lo que predijo el modelo. */
  matrix: number[][]
  /** Texto para lectores de pantalla y para el título. */
  title: string
}

/** Mezcla del blanco a un color según una fracción de 0 a 1. */
function shade(rgb: [number, number, number], fraction: number): string {
  const [r, g, b] = rgb.map((channel) =>
    Math.round(255 + (channel - 255) * fraction),
  )
  return `rgb(${r} ${g} ${b})`
}

const NAVY: [number, number, number] = [6, 50, 160]
const ORANGE: [number, number, number] = [240, 130, 30]

/**
 * Matriz de confusión como mapa de calor: la diagonal (aciertos) en azul y
 * los errores en naranja, más intensos cuantos más tickets.
 */
export function ConfusionHeatmap({
  labels,
  matrix,
  title,
}: ConfusionHeatmapProps) {
  const totals = matrix.map((row) => row.reduce((sum, n) => sum + n, 0))
  const data = labels.map((real, i) => ({
    id: real,
    data: labels.map((predicted, j) => ({ x: predicted, y: matrix[i][j] })),
  }))
  const rowIndex = new Map(labels.map((label, i) => [label, i]))

  function fraction(real: string, value: number): number {
    const total = totals[rowIndex.get(real) ?? 0]
    return total > 0 ? value / total : 0
  }

  return (
    <div className="heatmap" role="img" aria-label={title}>
      <ResponsiveHeatMap
        data={data}
        margin={{ top: 56, right: 16, bottom: 8, left: 96 }}
        axisTop={{ tickSize: 0, tickPadding: 8 }}
        axisLeft={{ tickSize: 0, tickPadding: 8 }}
        axisRight={null}
        axisBottom={null}
        xOuterPadding={0.04}
        xInnerPadding={0.04}
        yOuterPadding={0.04}
        yInnerPadding={0.04}
        colors={(cell) => {
          const value = cell.value ?? 0
          if (value === 0) return '#f4f7fc'
          const share = fraction(cell.serieId, value)
          return cell.serieId === cell.data.x
            ? shade(NAVY, 0.12 + 0.88 * share)
            : shade(ORANGE, 0.25 + 0.75 * Math.min(1, share * 2.2))
        }}
        labelTextColor={(cell) => {
          const value = cell.value ?? 0
          if (value === 0) return '#9aa5bf'
          const correct = cell.serieId === cell.data.x
          return correct && fraction(cell.serieId, value) > 0.45
            ? '#ffffff'
            : '#1b2340'
        }}
        borderRadius={2}
        isInteractive={false}
        animate={false}
        theme={{
          text: { fontFamily: 'inherit', fontSize: 12, fill: '#5b6785' },
          labels: { text: { fontSize: 14, fontWeight: 600 } },
        }}
      />
    </div>
  )
}
