---
description: Dev A frontend 3 — claim workspace (evidence, decision, signals)
argument-hint: [layout|decision|evidence|signals|letter-trace]
---
Stage F3 (Dev A). Build page 2 (Workspace) from `.claude/context/ui.md`. Part: $ARGUMENTS (default: all, in that order; one part per session if tokens are tight).

Read only: `.claude/context/ui.md` (Visual rules, Workspace), `frontend/src/api/schema.d.ts` (ClaimDetail, Decision, EvidenceStore types only), `useClaim`/`useClauses` hooks, `src/components/status/`.

Build `src/pages/WorkspacePage.tsx` and in `src/components/workspace/`: `ClaimHeader`, `AttachmentViewer`, `DecisionTab` (citations as `CitationChip` with tooltip resolving ev-* from the store and C-* from clauses), `EvidenceTable` (confidence bar), `SignalsTab` (fraud score gauge + weighted signal bars, consistency issues), `LetterTab`, `TraceTab`. Leave a slot for the review panel (F4).
Done when the 4 mock cases render correctly (003 shows 3 signals, 002 shows missing estimate) and typecheck/build pass. Update map.md. Reply in 5 lines max.
