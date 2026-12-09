# UI spec (React, product-grade but minimal)

Audience: claims handlers and fraud reviewers at an insurer. Dense, calm, professional. Light + dark mode via shadcn theme.
Language: French UI labels (product for Moroccan/French insurers), code in English.

## Visual rules
- shadcn defaults, one accent color (blue). Status colors only for meaning:
  COVERED = green, NOT_COVERED = gray, HUMAN_REVIEW = amber, fraud risk high = red, medium = amber, low = green, unknown = gray.
- Numbers right-aligned, amounts as `1 850,00 EUR` (fr-FR Intl). Dates fr-FR.
- Every AI-derived fact shows its source (evidence id badge) and confidence. Fraud signals never use the word "fraude": "Incoherence detectee".
- Loading = skeletons, empty states with one action, errors as toasts + inline retry.
- Components in `src/components/`, pages in `src/pages/`, one file per component, no component > 200 lines.

## Pages
1. Queue `/` — KPI row (total, automatic, in review, avg processing time) + table: claim id, incident type, date, declared amount, label badge, risk badge + score, status, waiting since. Filters: status, route, risk, search. Default sort: waiting longest first. Row click -> workspace. Button "Charger les cas de demo" calls seed when empty.
2. Workspace `/claims/:id` — header (id, label badge, route, eligible amount, actions). Three columns on desktop, stacked on mobile:
   - left: attachments (image viewer with zoom, PDF/txt preview), declared incident.
   - center tabs: Decision (explanation, rule matched, citations as chips -> hover shows evidence/clause text), Preuves (EvidenceStore table: id, source, fact, confidence bar, source_ref), Incoherences (consistency issues + fraud signals with weight bars, score gauge), Lettre (draft, copy button), Trace (timings per step, LLM calls, error states).
   - right: review panel (confirm / override with decision + amount + reason / request documents) and audit timeline.
   - "Mode demo" menu: reprocess without estimate / without image / LLM off.
3. New claim `/claims/new` — form (policy id, date, type, description, declared amount) + drag-and-drop files; submit -> redirect to workspace.
4. Analytics `/analytics` — live counts by label and route (bar), automation vs review rate, avg processing ms; eval block from /api/metrics.eval (accuracy, route accuracy, confusion matrix, invalid-citation rate, latency p95) or "Evaluation non executee".
5. Clauses `/clauses` — list C-01..C-05 with text (read-only).
