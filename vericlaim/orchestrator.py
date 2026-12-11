"""Pipeline: load -> validate -> agents (parallel, timeout) -> store -> clauses -> decide.

Every failure becomes an ErrorState; process() always returns a Decision.
decide() receives only the EvidenceStore and clause texts, never file paths or raw files.

  python -m vericlaim.orchestrator CLM-SYN-001      -> results/CLM-SYN-001.json
  python -m vericlaim.orchestrator data/sample-claim
"""
from __future__ import annotations

import asyncio
import hashlib
import json
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path

from vericlaim import config, store as store_mod
from vericlaim.agents import document_agent, form_agent, image_agent
from vericlaim.ingestion import classify_attachment, load_case, load_folder
from vericlaim.models import (CoverageDecision, Decision, ErrorState, Evidence, EvidenceStore,
                              Route, Trace)

MISSING_IMAGE = "missing: damage image (C-03)"
MISSING_ESTIMATE = "missing: repair estimate (C-03)"
REVIEWED_DEMO_CLAIM_ID = "CLM-SYN-001"


@dataclass
class Collected:
    """Everything the evidence side produced; the only thing handed to the decision side is `store`."""
    claim_id: str
    store: EvidenceStore
    error_states: list[ErrorState] = field(default_factory=list)
    timings_ms: dict[str, float] = field(default_factory=dict)


def _add(states: list[ErrorState], new) -> None:
    for s in new:
        if s not in states:
            states.append(s)


async def _guarded(name: str, fn, *args, timings: dict[str, float]):
    """Run a sync agent in a thread with a timeout. Returns (evidences, errors); never raises."""
    t0 = time.perf_counter()
    try:
        out = await asyncio.wait_for(asyncio.to_thread(fn, *args), config.AGENT_TIMEOUT_S)
        return out, []
    except Exception:  # crash or timeout -> error state, pipeline goes on
        return None, [ErrorState.extraction_failed]
    finally:
        timings[name] = round((time.perf_counter() - t0) * 1000, 1)


def _load(target: str):
    p = Path(target)
    if p.exists():
        return load_folder(p), p.resolve().name if p.is_dir() else p.resolve().parent.name
    return load_case(target), target


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _annotate(ev: Evidence, path: Path, zones: dict[str, str], known_images: dict[str, str]) -> None:
    """Add what the file alone cannot say: the zone the user chose, and reuse in another claim."""
    if zone := zones.get(path.name):
        ev.attributes.update(zone=zone, zone_source="declared")
    if other := known_images.get(_sha256(path)):
        ev.attributes["also_used_in"] = other


async def collect(target: str | Path, zones: dict[str, str] | None = None,
                  known_images: dict[str, str] | None = None, *, seeded_reprocess: bool = False) -> Collected:
    """target = claim id (claims.json) or a claim folder. Never raises.

    zones: file name -> zone chosen for that photo. known_images: sha256 -> claim id that already holds it.
    """
    timings: dict[str, float] = {}
    states: list[ErrorState] = []
    t0 = time.perf_counter()
    try:
        result, fallback_id = _load(str(target))
    except Exception:
        return Collected(str(target), store_mod.build(str(target), [], ["input could not be loaded"]),
                         [ErrorState.invalid_input], timings)
    claim_id = result.claim.claim_id if result.claim else fallback_id
    timings["load"] = round((time.perf_counter() - t0) * 1000, 1)

    t0 = time.perf_counter()
    issues = result.check()
    _add(states, [i.state for i in issues])
    timings["validate"] = round((time.perf_counter() - t0) * 1000, 1)

    # fan out: one task per usable file + the form agent
    jobs: list[tuple[str, Path, object]] = []  # (kind, path, coroutine)
    missing_files = 0
    for f in result.files:
        if not f.is_file():
            missing_files += 1
            continue
        kind = classify_attachment(f)
        if kind == "estimate":
            jobs.append(("estimate", f, _guarded(f"document:{f.name}", document_agent.run, f, timings=timings)))
        elif kind == "image":
            backend = "auto"
            if claim_id == REVIEWED_DEMO_CLAIM_ID and (
                (str(target) == claim_id and f == image_agent.REVIEWED_DEMO_IMAGE)
                or (seeded_reprocess and f.name == image_agent.REVIEWED_DEMO_IMAGE.name)
            ):
                backend = "reviewed-demo"
            jobs.append(("image", f, _guarded(f"image:{f.name}", image_agent.run, f, backend, timings=timings)))
    form_job = _guarded("form", form_agent.run, result.claim, result.policy,
                        result.claim_ref, result.policy_ref, timings=timings)
    t0 = time.perf_counter()
    outs = await asyncio.gather(form_job, *[j[2] for j in jobs])
    timings["agents"] = round((time.perf_counter() - t0) * 1000, 1)

    evidences: list[Evidence] = []
    form_out, form_err = outs[0]
    evidences += form_out or []
    _add(states, form_err)
    has_image = has_estimate = False
    for (kind, path, _), (out, errs) in zip(jobs, outs[1:]):
        _add(states, errs)
        if out is None:
            continue
        if kind == "image":  # image_agent returns (Evidence | None, errors)
            ev, errs = out
            _add(states, errs)
            if ev is not None:
                _annotate(ev, path, zones or {}, known_images or {})
                evidences.append(ev)
                has_image = True
        else:  # document_agent returns (list[Evidence], errors)
            evs, errs = out
            _add(states, errs)
            evidences += evs
            has_estimate = has_estimate or any(e.evidence_id == "ev-pdf-estimate-amount" for e in evs)

    # missing / unreadable attachments are not evidence: they become consistency issues
    missing = []
    if not has_image:
        missing.append(MISSING_IMAGE)
    if not has_estimate:
        missing.append(MISSING_ESTIMATE)
    if missing_files:
        missing.append(f"missing: {missing_files} attached file(s) not found")

    t0 = time.perf_counter()
    try:
        store = store_mod.build(claim_id, evidences, missing)
    except Exception:  # schema break -> keep the pipeline alive with an empty store
        store = store_mod.build(claim_id, [], missing + ["evidence store failed schema validation"])
        _add(states, [ErrorState.extraction_failed])
    timings["store"] = round((time.perf_counter() - t0) * 1000, 1)
    return Collected(claim_id, store, states, timings)


# ---------- decision side (Dev B) ----------

def _load_clauses() -> dict[str, str]:
    try:
        from vericlaim.contract import clauses  # Dev B (B1); absent -> no clause texts
        return dict(clauses.load_clauses())
    except Exception:
        return {}


def _stub_decide(store: EvidenceStore, clauses: dict[str, str]) -> Decision:
    """Used until vericlaim.reasoning.arbiter exists (or if it crashes): always routes to a human."""
    return Decision(claim_id=store.claim_id, coverage_decision=CoverageDecision.undetermined,
                    route=Route.human_review, fraud_score=0.0, fraud_risk="unknown",
                    missing_evidence=[i for i in store.consistency.issues if i.startswith("missing")],
                    confidence=0.0, error_states=[ErrorState.needs_human_review],
                    explanation="Decision engine unavailable: routed to human review.")


def _decide(store: EvidenceStore, clauses: dict[str, str]) -> Decision:
    try:
        from vericlaim.reasoning.arbiter import decide  # Dev B (B5)
    except ImportError:
        return _stub_decide(store, clauses)
    try:
        return decide(store, clauses)
    except Exception:
        d = _stub_decide(store, clauses)
        d.error_states = [ErrorState.needs_human_review, ErrorState.extraction_failed]
        return d


async def process_full_async(target: str | Path, **context) -> tuple[Decision, EvidenceStore]:
    """Decision plus the EvidenceStore it was based on (for the UI / audits)."""
    try:
        c = await collect(target, **context)
    except Exception:  # last resort: collect() is not supposed to raise
        empty = EvidenceStore(claim_id=str(target), evidences=[])
        d = _stub_decide(empty, {})
        d.error_states = [ErrorState.extraction_failed, ErrorState.needs_human_review]
        return d, empty
    t0 = time.perf_counter()
    clauses = _load_clauses()
    c.timings_ms["clauses"] = round((time.perf_counter() - t0) * 1000, 1)
    t0 = time.perf_counter()
    decision = _decide(c.store, clauses)  # store + clause texts only
    c.timings_ms["decide"] = round((time.perf_counter() - t0) * 1000, 1)

    try:
        from vericlaim.reasoning import letter  # Dev B (B6)
        decision.letter_draft = letter.draft(decision, clauses)
    except Exception:  # no letter must never cost the decision
        pass

    # evidence-side error states are part of the outcome and lower confidence (x0.8 each, spec)
    new = [s for s in c.error_states if s not in decision.error_states]
    if new:
        decision.error_states = decision.error_states + new
        decision.confidence = round(decision.confidence * 0.8 ** len(new), 4)
    decision.trace = Trace(timings_ms={**decision.trace.timings_ms, **c.timings_ms},
                           llm_calls=decision.trace.llm_calls, tokens=decision.trace.tokens,
                           est_cost_eur=decision.trace.est_cost_eur)
    return decision, c.store


async def process_async(target: str | Path) -> Decision:
    return (await process_full_async(target))[0]


def process(target: str | Path) -> Decision:
    return asyncio.run(process_async(target))


def process_full(target: str | Path, **context) -> tuple[Decision, EvidenceStore]:
    return asyncio.run(process_full_async(target, **context))


def write_result(decision: Decision) -> Path:
    config.RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    out = config.RESULTS_DIR / f"{decision.claim_id}.json"
    out.write_text(json.dumps(decision.to_output(), indent=2, ensure_ascii=False), encoding="utf-8")
    return out


def main(args: list[str]) -> None:
    if not args:
        sys.exit("usage: python -m vericlaim.orchestrator <CLAIM_ID | claim-folder>")
    for target in args:
        d = process(target)
        print(f"{d.claim_id}: {d.label} route={d.route.value} errors={[e.value for e in d.error_states]} "
              f"-> {write_result(d)}")


if __name__ == "__main__":
    main(sys.argv[1:])
