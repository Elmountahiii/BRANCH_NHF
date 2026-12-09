---
description: Dev A frontend 2 — claims queue page
---
Stage F2 (Dev A). Build page 1 (Queue) from `.claude/context/ui.md`.

Read only: `.claude/context/ui.md` (Visual rules, Queue), `frontend/src/api/schema.d.ts` (ClaimSummary only), `frontend/src/hooks/useClaims.ts`, the shadcn components you use.

Build `src/pages/QueuePage.tsx` + components `KpiRow`, `ClaimsTable`, `LabelBadge`, `RiskBadge`, `ClaimFilters`. Filters and sort in URL search params. Seed button when empty. Shared badges go in `src/components/status/` (reused by the workspace).
Done when it works with `VITE_USE_MOCKS=true`, and `npm run typecheck && npm run build` pass. Update map.md. Reply in 5 lines max.
