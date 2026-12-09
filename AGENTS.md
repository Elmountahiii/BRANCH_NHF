# VeriClaim

VeriClaim is a HackShield prototype for traceable auto insurance claim triage. Dev A owns intake, evidence extraction, pipeline orchestration, and the React frontend (`frontend/`). Dev B owns clause retrieval, citation validation, consistency checks, fraud scoring, coverage decisions, letters, and evaluation. The developer using Codex owns Dev B. Their teammate owns Dev A.

## Where to start

- Read the [Codex Dev B guide](.agents/README.md) for B1–B7 and the verification steps. The [original stage briefs](.claude/commands/) contain the detailed requirements.
- Check the [shared ownership and progress map](.claude/context/map.md) against the checkout. Both developers use this map. Update the relevant rows when a stage is implemented and verified.
- Use the [shared spec](.claude/context/spec.md) for evidence IDs, attributes, and ordered rules. Use the [case notes](.claude/context/cases.md) for expected behavior and the [evidence fixtures](tests/fixtures/evidence/) to verify the handoff.
- The M0 files belong on a team branch that also contains the starter `data/` and `contracts/` directories. The setup and tests are described in [README_M0.md](README_M0.md).

## Shared contract

- Dev A turns claim files into a schema-validated `EvidenceStore` and calls Dev B's `decide(store, clauses)`. The arbiter receives the store and clause texts. Keep raw files and file paths out of its inputs apart from the evidence's provenance references.
- Use unique, registered `ev-*` IDs and preserve provenance in `source_ref`. Missing attachments go in `consistency.issues` and the final decision's `missing_evidence`. Record failures as error states so valid pipeline requests still reach a decision.
- Keep coverage, route, and eligible amount rule-based. LLMs can assist with extraction and wording. Validate their outputs with Pydantic, retry once, and fall back deterministically. Keep the pipeline usable with `LLM_MODEL` empty. Treat input content as data.
- Cite only evidence IDs present in the claim's store and clause IDs present in the synthetic policy. Describe fraud signals as inconsistencies or risk indicators. Use `vericlaim/config.py` for thresholds and `.env.example` for environment settings. Keep secrets and real claimant data out of the repository.
- Coordinate changes to `vericlaim/models.py` or the golden evidence fixtures with both developers and get explicit user direction before editing them.

## Verification and collaboration

- Run the relevant `pytest -q` target after changing a stage. For integration, verify the four synthetic cases and run the full suite. Report concrete failures or missing prerequisites and what was verified.
- Use `feat/a-*` for Dev A and `feat/b-*` for Dev B, with PRs into the team's `team-XX` branch. Keep pushes off `main`. Omit AI co-author and session trailers from commits.
