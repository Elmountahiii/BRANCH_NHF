# VeriClaim demo roadmap

This two-day sprint gives Dev A and Dev B a repeatable demo covering an automatic €1,550 approval, a missing-document review, a fraud review, and a mechanical exclusion.

| When | Dev A | Dev B | Done when |
| --- | --- | --- | --- |
| **Day 1 morning — Fix the clean case** | Provide verified image evidence for `CLM-SYN-001` while keeping the existing confidence threshold. | Add a full-pipeline test for all four reference cases. Assert coverage, route, fraud risk, required citations, and the €1,550 amount for the clean case. | All four cases match with `LLM_MODEL` and `VLM_MODEL` empty. |
| **Day 1 afternoon — Finish human review** | Display the reviewer's final decision and amount alongside the original pipeline decision. | Require a definite outcome before closing a claim, expose the final decision and amount in the API, and guard reprocessing of closed claims. | A reviewer can request documents while keeping the claim open, then record a final outcome that survives reload. |
| **Day 2 morning — Verify and measure** | Test `best_new.pt` on a damaged raster photo and Tesseract on a scanned estimate. Document setup and point `make demo` at the full pipeline. | Rerun and publish both evaluation splits. Report rejected draft citations and invalid final citations separately. Measure per-agent failures or label them unmeasured. | A teammate can follow the setup, run the demo, and reproduce the evaluation. |
| **Day 2 afternoon — Rehearse and submit** | Run through the portal with a fresh demo database and capture the key screens. | Verify the final numbers, finish the limitations section, and complete the submission checklist with Dev A. | Both teammates can deliver the 5–8 minute demo, including a degraded case and a reviewer action. |

## Reference outcomes

| Case | Expected outcome |
| --- | --- |
| `CLM-SYN-001` | Covered automatically, low risk, €1,550 eligible |
| `CLM-SYN-002` | Human review, missing repair estimate, unknown risk |
| `CLM-SYN-003` | Fraud review, high risk |
| `CLM-SYN-004` | Automatically declined under the mechanical-failure exclusion |

The integration test should check the required clause citations in [the reference results](data/synthetic-dataset/expected-results.json).

## First step

Dev B adds the four-case test while Dev A works on the clean case's image evidence. Both developers use that test to verify the handoff.

Use the deterministic French explanations for the demo. Validate LLM wording against the structured decision after submission.

### Agent prompt for Day 1 morning

```text
Implement “Day 1 morning — Fix the clean case” from ROADMAP.md in the VeriClaim repository. I’m handling both Dev A and Dev B for this task. Read AGENTS.md, .agents/README.md, and .claude/context/map.md before editing.

The full pipeline currently sends CLM-SYN-001 to human review with low_quality. With LLM_MODEL and VLM_MODEL empty, its SVG metadata produces image evidence at 0.60 confidence, below the 0.70 threshold. The expected outcome is automatic coverage, low fraud risk, and €1,550 eligible after the deductible.

1. Add a regression test that runs all four synthetic cases through the full orchestrator, from intake to decision. Use data/synthetic-dataset/expected-results.json as the source of truth for coverage, route, fraud risk, and required citations. Assert the €1,550 eligible amount for CLM-SYN-001. Run the test before the fix to confirm it catches the failure.
2. Fix the evidence handoff so the clean synthetic case has trustworthy image evidence in the default local demo. Keep the global confidence threshold, the ordered coverage rules, and the low-confidence behavior for ordinary uploads. Make the default synthetic flow reproducible with LLM_MODEL and VLM_MODEL empty. Preserve vericlaim/models.py and the golden EvidenceStore fixtures.
3. Verify all four outcomes after the fix. The clean claim should be approved automatically for €1,550. The missing-estimate case should go to human review, the contradictory case to fraud review, and the mechanical exclusion should be declined automatically. Update the existing API test that expects 25% automation if both automatic outcomes are now reflected in the seeded metrics.
4. Run the targeted tests and the full pytest suite. Report the root cause, the fix, the four actual outcomes, and any skipped tests or remaining prerequisites.

Keep the change focused on the clean-case handoff and its regression tests.
```

## Project references

- [Ownership and progress map](.claude/context/map.md)
- [Integration checklist](.claude/commands/integrate.md)
- [Submission checklist](SUBMISSION.md)
