---
description: Dev A frontend 5 — new claim form with uploads
---
Stage F5 (Dev A). Build page 3 (New claim) from `.claude/context/ui.md`.

Read only: `.claude/context/ui.md` (New claim), `.claude/context/spec-api.md` (POST /api/claims), `useUpload` hook.

Build `src/pages/NewClaimPage.tsx` with react-hook-form + zod (same rules as backend: amount > 0, ISO date, required description), drag-and-drop file zone (images, pdf, txt; max 10 MB each; previews), submit as multipart, progress state, redirect to `/claims/:id`. Show backend 422 detail inline.
Done when typecheck/build pass and the form submits on mocks. Update map.md. Reply in 5 lines max.
