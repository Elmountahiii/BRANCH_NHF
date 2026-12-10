import { z } from 'zod'

/** Shape of results/eval-report.json (eval/metrics.py). The API types it as a free object. */
const ratio = z.object({ value: z.number().nullable(), numerator: z.number(), denominator: z.number() })
const matrix = z.record(z.string(), z.record(z.string(), z.number()))
const split = z.object({
  metrics: z.object({
    selected_cases: z.number(),
    coverage_accuracy: ratio,
    route_accuracy: ratio,
    rejected_draft_citation_rate: ratio.optional(),
    invalid_final_citation_rate: ratio.optional(),
    coverage_confusion: matrix,
    route_confusion: matrix,
    latency_ms: z.record(z.string(), z.object({ p95_ms: z.number(), samples: z.number() })),
  }),
})
export const evalReportSchema = z.object({ splits: z.record(z.string(), split) })

export type Ratio = z.infer<typeof ratio>
export type Matrix = z.infer<typeof matrix>
export type SplitMetrics = z.infer<typeof split>['metrics']
