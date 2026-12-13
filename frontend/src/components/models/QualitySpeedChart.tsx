import {
  ResponsiveScatterPlot,
  type ScatterPlotLayerProps,
} from '@nivo/scatterplot'
import {
  isBaseline,
  kindLabel,
  shortName,
  type Comparison,
} from '../../api/metrics'

type Point = { x: number; y: number; name: string }

/** Color de cada tipo de enfoque, el mismo del mockup. */
const KIND_COLORS: Record<string, string> = {
  'Cloud LLM': '#3cc858',
  'Local LLM': '#1eb4e6',
  'Classic ML': '#0632a0',
}

/** El eje es logarítmico: 0 s no se puede dibujar, así que usamos un mínimo. */
const MIN_SECONDS = 0.0001

/** Escribe el nombre y el F1 junto a cada punto. */
function Labels({ nodes }: ScatterPlotLayerProps<Point>) {
  return (
    <g>
      {nodes.map((node) => (
        <text
          key={node.id}
          x={node.x + 10}
          y={node.y + 4}
          fontSize={13}
          fill="#1b2340"
        >
          {node.data.name} {node.data.y.toFixed(2)}
        </text>
      ))}
    </g>
  )
}

/**
 * Calidad (F1 medio) frente a velocidad (segundos por ticket, en escala
 * logarítmica). Arriba a la izquierda: mejor y más rápido.
 */
export function QualitySpeedChart({ comparison }: { comparison: Comparison }) {
  const approaches = comparison.results.filter((r) => !isBaseline(r))
  const baseline = comparison.results.find(isBaseline)
  const kinds = [...new Set(approaches.map((r) => kindLabel(r.kind)))]
  const data = kinds.map((kind) => ({
    id: kind,
    data: approaches
      .filter((r) => kindLabel(r.kind) === kind)
      .map((r) => ({
        x: Math.max(r.seconds_per_ticket, MIN_SECONDS),
        y: r.f1_mean,
        name: shortName(r.name).split(' · ')[0],
      })),
  }))
  const summary = approaches
    .map(
      (r) =>
        `${shortName(r.name)}: F1 ${r.f1_mean.toFixed(2)} in ${r.seconds_per_ticket.toFixed(2)} s`,
    )
    .join('; ')

  return (
    <figure className="chart-card">
      <figcaption>
        <span className="chart-title">Quality vs speed</span>
        <span className="chart-legend">
          {kinds.map((kind) => (
            <span key={kind}>
              <span
                className="legend-dot"
                style={{ background: KIND_COLORS[kind] ?? '#5b6785' }}
              />
              {kind}
            </span>
          ))}
        </span>
      </figcaption>
      <div className="chart-area" role="img" aria-label={summary}>
        <ResponsiveScatterPlot<Point>
          data={data}
          margin={{ top: 16, right: 110, bottom: 48, left: 48 }}
          xScale={{ type: 'log', base: 10, min: MIN_SECONDS, max: 100 }}
          yScale={{ type: 'linear', min: 0.2, max: 0.7 }}
          colors={(serie) => KIND_COLORS[String(serie.serieId)] ?? '#5b6785'}
          nodeSize={14}
          axisBottom={{
            tickValues: [0.001, 0.1, 10],
            format: (value) => `${value} s`,
            legend: 'Seconds per ticket (log scale) →',
            legendPosition: 'middle',
            legendOffset: 38,
          }}
          axisLeft={{ tickValues: [0.3, 0.5, 0.7] }}
          gridYValues={[0.3, 0.5, 0.7]}
          enableGridX={false}
          markers={
            baseline
              ? [
                  {
                    axis: 'y',
                    value: baseline.f1_mean,
                    lineStyle: { stroke: '#5b6785', strokeDasharray: '4 4' },
                    legend: `Baseline ${baseline.f1_mean.toFixed(2)}`,
                    legendPosition: 'bottom-right',
                    textStyle: { fontSize: 12, fill: '#5b6785' },
                  },
                ]
              : []
          }
          layers={['grid', 'axes', 'markers', 'nodes', Labels]}
          isInteractive={false}
          theme={{
            text: { fontFamily: 'inherit', fontSize: 12, fill: '#5b6785' },
          }}
        />
      </div>
      <p className="chart-note">
        Higher is more accurate; further left is faster.
      </p>
    </figure>
  )
}
