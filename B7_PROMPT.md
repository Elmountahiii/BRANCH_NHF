# Implement VeriClaim Dev B stage B7

I’m Dev B. Implement B7, the evaluation stage, and follow [AGENTS.md](AGENTS.md). The goal is to measure how the full pipeline handles normal claims, missing evidence, contradictions, and invalid inputs. Use the [B7 brief](.claude/commands/b7-eval.md), the perturbation rules in the [case notes](.claude/context/cases.md), the [official expected results](data/synthetic-dataset/expected-results.json), and `Decision` and `Trace` in [models.py](vericlaim/models.py).

## Generate cases

Implement `eval/perturb.py`. Use a fixed seed to generate about 60 synthetic variants from the four reference claims. Save each case under `eval/cases/<id>/` with its own inputs and a `label.json` containing `coverage_decision`, `route`, `required_citations`, and `fraud_label`. Record expected error states for cases that exercise error handling. Store a reproducible split in `split.json` with about one-third for development and two-thirds for frozen testing. Use only the development split for tuning.

Label each variant from the documented rule order before running the pipeline. Choose baselines where the mutation can exercise its intended rule. Keep the source claims and attachments intact.

| Variant | Expected behavior |
| --- | --- |
| Remove the estimate or image from an otherwise covered claim | Human review under `C-03`. |
| Move the incident date outside the policy period | Automatic decline under `C-01`. |
| Change the incident type to an excluded mechanical failure | Automatic decline under `C-02`, even if evidence is also missing. |
| Inflate the declared amount or date the estimate before the incident | Fraud review under `C-04` when earlier rules allow the case to reach that check. |
| Use an unreadable estimate or a blank image | Record the quality issue and follow the missing-evidence rule when required evidence is unavailable. |
| Supply malformed JSON or an unknown policy | Record `invalid_input` and route to human review. |
| Add an instruction to a document, disable the LLM, or mock an invented citation | Check that document instructions and disabling the LLM preserve the expected decision. Check that an invented citation triggers `citation_invalid`. |

## Run and report

Implement `eval/run_eval.py` against Dev A’s real A5 `vericlaim.orchestrator.process` interface. Check its signature in the checkout before wiring it. Run every case in the selected split and save its decision and available step timings. Capture per-case failures and keep running. Include failed cases in the report so they cannot silently inflate accuracy.

Implement `eval/metrics.py` and write `results/eval-report.json` and `results/eval-report.md`. Report development and test results separately. Include decision and route accuracy with confusion matrices, human-review rate, invalid-citation rate, required-clause recall, fraud precision/recall/F1, mean and p95 latency per step, agent failure rate, LLM calls and tokens per claim, and estimated API cost. Define the fraud-positive label and metric denominators, record the run configuration and hardware, and report unavailable measurements as unmeasured. Use €0 in API cost for a verified local-only run and note that it uses local hardware.

## Verify

- Verify repeatability with the same seed, disjoint splits, and rule-based label generation. Check the metric calculations on a small set with known expected results. Run the full pytest suite.
- Run `python -m eval.run_eval --split dev`, then `python -m eval.run_eval --split test` once A5 is connected. Confirm that both reports retain separate results for each split and that each selected case has an outcome or a recorded failure.
- If A5 is absent, finish and test the generator, metrics, and runner pieces that can be tested independently. Report the missing orchestrator as the blocker for measured end-to-end results. Mark B7 done in the [shared progress map](.claude/context/map.md) after a real test-split run produces the reports.

Limit implementation to B7 and its tests. Summarize what ran, the report paths, and measured results or concrete blockers.
