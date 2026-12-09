---
description: Dev A frontend 4 — human review panel + audit timeline + demo mode
---
Stage F4 (Dev A). Build the review panel, audit timeline and "Mode demo" menu of the Workspace.

Read only: `.claude/context/spec-api.md` (ReviewAction, AuditEvent, reprocess), `.claude/context/ui.md` (Workspace right column), `useReview`/`useReprocess` hooks, `WorkspacePage.tsx` slot.

Build in `src/components/review/`: `ReviewPanel` (confirm / override dialog with decision select, amount, reason >= 10 chars validated client-side / request documents with reason), `AuditTimeline`, `DemoModeMenu` (reprocess without estimate / without image / LLM off). Optimistic update of status, invalidate claim + claims queries, toast on success/error. Disable actions when status is closed.
Done when it works on mocks and typecheck/build pass. Update map.md. Reply in 5 lines max.
