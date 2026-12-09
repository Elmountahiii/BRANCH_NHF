# Implement VeriClaim Dev B stage B6

I’m Dev B. Implement B6, the French decision letter draft, and follow [AGENTS.md](AGENTS.md). B5 already returns a `Decision`. B6 turns that result into a short letter an insurance reviewer can read before sending it to the claimant.

Read the [B6 brief](.claude/commands/b6-letter.md), the `Decision`, `CoverageDecision`, and `Route` models in [models.py](vericlaim/models.py), and the `Clause` definition in [clauses.py](vericlaim/contract/clauses.py). Check the [case notes](.claude/context/cases.md) for representative decisions.

## Implement

Create `vericlaim/reasoning/letter.py` with `draft(decision, clauses) -> str`. Use deterministic French templates with the header `PROJET - NON CONTRACTUEL`. Use the decision and the supplied clause mapping as the sources for the letter.

| Outcome | Letter content |
| --- | --- |
| Automatic acceptance | State the eligible amount in euros after the `franchise` and include the relevant cited clause IDs. Preserve a zero eligible amount when present. |
| Automatic decline | State that the incident is outside the coverage and quote the ID and title of the applicable clause cited in the decision. Preserve the title as written in the supplied policy. |
| Human review or fraud review | Say `Votre dossier a été transmis pour examen.` Use neutral wording and avoid accusing the claimant. |

The current `Decision` provides `eligible_amount_eur`, but carries no numeric deductible. With this interface, say the eligible amount is after the deductible and cite `C-05` when present. Report the numeric deductible as a handoff gap if the team wants to display it separately. Keep the renderer callable with `draft(decision, clauses)`.

The French templates are the baseline. For optional LLM polish, use the existing [LLM helper](vericlaim/llm.py) only when `LLM_MODEL` is enabled. Validate that the returned text preserves the draft header, all numbers, all clause IDs, and the meaning of the outcome. Use the template if the helper fails or validation fails.

## Verify

Add `tests/test_letter.py` covering automatic acceptance, automatic decline, human review, and fraud review. Check the draft header, the eligible amount and deductible wording on acceptance, the cited clause ID and title on decline, and the neutral wording on both review routes. Verify that review letters contain no `fraude` and that zero is rendered as an amount when applicable. If adding LLM polish, mock it and verify that an altered amount or clause ID triggers the template fallback.

Limit changes to the B6 renderer, its tests, and the B6 row in the [shared progress map](.claude/context/map.md). Run `python -m pytest -q tests/test_letter.py`, then `python -m pytest -q`. Mark B6 done after the checks pass and report the tests and any handoff gap.
