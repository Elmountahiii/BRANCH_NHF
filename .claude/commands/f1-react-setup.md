---
description: Dev A frontend 1 — React app skeleton + typed API client + mocks
---
Stage F1 (Dev A). Create `frontend/`.

Read only: `.claude/context/spec-api.md`, `.claude/context/ui.md`, `frontend/src/api/openapi.json` if it exists.

Build:
- Vite + React + TypeScript (strict). Tailwind + shadcn/ui (init, then add: button, badge, card, table, tabs, dialog, select, input, textarea, sonner, skeleton, tooltip). React Router, TanStack Query, Recharts, lucide-react.
- `npm run gen:api` = openapi-typescript openapi.json -> `src/api/schema.d.ts`. `src/api/client.ts`: typed fetch wrapper (base URL from `VITE_API_URL`), errors to toasts.
- Mocks: if `VITE_USE_MOCKS=true`, `src/api/mocks.ts` serves the 4 cases built from `tests/fixtures/evidence/*.json` (import as JSON) + hand-made decisions matching `.claude/context/cases.md` expected results. Same function signatures as the real client.
- `src/hooks/` one TanStack hook per endpoint (useClaims, useClaim, useReview, useMetrics, useClauses, useUpload, useReprocess).
- App shell per ui.md: sidebar (Queue, New claim, Analytics, Clauses), top bar with product name "VeriClaim" and a mock/live indicator. Routes exist with placeholder pages.
- Scripts: dev, build, lint, typecheck, gen:api. `.env.example` with VITE_API_URL and VITE_USE_MOCKS.

Done when `npm run typecheck && npm run build` pass. Update map.md. Reply in 5 lines max. Do not write page content yet.
