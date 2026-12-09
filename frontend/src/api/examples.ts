import type { ClassifyRequest } from './types'

type Example = ClassifyRequest & { label: string }

// Tickets de ejemplo para la demo. Son nuevos: no salen del test manual
// ni de los datos de entrenamiento.
export const EXAMPLES: Example[] = [
  {
    label: 'Backup',
    subject: 'Nightly backup to AWS failed again',
    description:
      'Our nightly backup to AWS did not run for the second time this week. We need it fixed today, this is getting frustrating.',
  },
  {
    label: 'ILM in Spanish',
    subject: 'Duda sobre las reglas de retención',
    description:
      'Hola, queremos saber si podemos cambiar el periodo de retención de los documentos de facturas antes de fin de año. No es urgente.',
  },
  {
    label: 'Data Lakes',
    subject: 'Data Lakes export shows missing tables',
    description:
      'Since this morning the export to our data lake is missing two SAP tables. Reporting for the monthly close starts tomorrow.',
  },
]
