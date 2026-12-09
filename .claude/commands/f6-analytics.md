---
description: Dev A frontend 6 — analytics + clauses pages, then switch to live API
argument-hint: [analytics|clauses|live]
---
Stage F6 (Dev A). Part: $ARGUMENTS (default all).

Read only: `.claude/context/ui.md` (Analytics, Clauses), `.claude/context/spec-api.md` (/api/metrics, /api/clauses), `useMetrics`/`useClauses` hooks.

- analytics: `src/pages/AnalyticsPage.tsx` — Recharts bars for counts by label and route, automation/review rate cards, avg processing ms; eval block (accuracy, route accuracy, confusion matrix as a table heatmap, invalid-citation rate, p95 latency) or an empty state "Evaluation non executee". Show only numbers returned by the API.
- clauses: `src/pages/ClausesPage.tsx` read-only list.
- live: set `VITE_USE_MOCKS=false`, run `npm run gen:api` against the real openapi.json, fix type errors, smoke-test all pages against `uvicorn api.main:app`. List any API mismatch for Dev B instead of patching the backend.
Done when typecheck/build pass. Update map.md. Reply in 5 lines max.
