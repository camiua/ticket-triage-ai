import { ResponsiveBar } from '@nivo/bar'
import type { ClassMetrics } from '../../api/metrics'

type PerValueBarsProps = {
  /** Métricas de cada valor del campo elegido (Archive, Backup…). */
  perClass: Record<string, ClassMetrics>
  title: string
}

const METRIC_COLORS = { Precision: '#0632a0', Recall: '#1eb4e6', F1: '#3cc858' }

/**
 * Precision, recall y F1 de cada valor del campo. Los valores sin tickets
 * reales (support 0) no se dibujan: no hay nada que medir.
 */
export function PerValueBars({ perClass, title }: PerValueBarsProps) {
  const data = Object.entries(perClass)
    .filter(([, metrics]) => metrics.support > 0)
    .map(([value, metrics]) => ({
      value,
      Precision: metrics.precision,
      Recall: metrics.recall,
      F1: metrics.f1,
    }))
  const empty = Object.entries(perClass)
    .filter(([, metrics]) => metrics.support === 0)
    .map(([value]) => value)

  return (
    <div className="per-value">
      <div className="per-value-legend">
        {Object.entries(METRIC_COLORS).map(([name, color]) => (
          <span key={name}>
            <span className="legend-dot square" style={{ background: color }} />
            {name}
          </span>
        ))}
      </div>
      <div className="bars" role="img" aria-label={title}>
        <ResponsiveBar
          data={data}
          keys={['Precision', 'Recall', 'F1']}
          indexBy="value"
          groupMode="grouped"
          valueScale={{ type: 'linear', min: 0, max: 1 }}
          margin={{ top: 8, right: 8, bottom: 28, left: 36 }}
          padding={0.3}
          innerPadding={2}
          colors={({ id }) => METRIC_COLORS[id as keyof typeof METRIC_COLORS]}
          axisLeft={{ tickValues: [0, 0.5, 1] }}
          gridYValues={[0, 0.5, 1]}
          enableLabel={false}
          isInteractive={false}
          animate={false}
          theme={{
            text: { fontFamily: 'inherit', fontSize: 12, fill: '#5b6785' },
          }}
        />
      </div>
      {empty.length > 0 && (
        <p className="chart-note">
          No tickets with {empty.join(', ')} in this set, so there is nothing to
          measure.
        </p>
      )}
    </div>
  )
}
