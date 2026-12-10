"""Run one frozen evaluation split through Dev A's folder-processing entry point."""
import argparse
import asyncio
import inspect
import json
import os
import platform
import re
from collections.abc import Callable
from contextlib import ExitStack
from pathlib import Path
from tempfile import NamedTemporaryFile
from time import perf_counter
from types import SimpleNamespace
from unittest.mock import patch

from eval.metrics import render_markdown, summarize
from eval.perturb import CASES_DIR, generate_cases
from vericlaim import config
from vericlaim.contract.citations import citation_candidates, validate_citations
from vericlaim.contract.clauses import load_clauses
from vericlaim.models import CoverageDecision, Decision, EvidenceStore, Route

_CASE_ID = re.compile(r"[a-zA-Z0-9-]+")


def _load_processor() -> Callable:
    try:
        from vericlaim.orchestrator import process_full
    except ModuleNotFoundError as exc:
        if exc.name == "vericlaim.orchestrator":
            raise RuntimeError("A5 is missing (vericlaim.orchestrator.process_full). Connect A5 to run the pipeline.") from None
        raise RuntimeError(f"A5 could not load its dependency {exc.name!r}.") from None
    except ImportError as exc:
        raise RuntimeError("A5 does not expose vericlaim.orchestrator.process_full.") from exc

    signature = inspect.signature(process_full)
    try:
        if "folder" in signature.parameters:
            signature.bind(folder=Path("."))
            return lambda folder: process_full(folder=folder)
        signature.bind(Path("."))
    except TypeError as exc:
        raise RuntimeError(f"A5 process{signature} must accept a case folder.") from exc
    return process_full


async def _await_decision(result):
    return await result


def _read_label(path: Path) -> dict:
    label = json.loads(path.read_text(encoding="utf-8"))
    if (not isinstance(label, dict) or not isinstance(label.get("scenario"), str)
            or label.get("coverage_decision") not in tuple(CoverageDecision)
            or label.get("route") not in tuple(Route) or type(label.get("fraud_label")) is not bool):
        raise ValueError("Invalid evaluation label")
    for field in ("required_citations", "expected_error_states"):
        values = label.get(field, [])
        if not isinstance(values, list) or not all(isinstance(value, str) for value in values):
            raise ValueError(f"Invalid {field} in evaluation label")
    return label


def _usage(decision: Decision, *, provider_disabled: bool, mocked: bool) -> dict:
    trace = decision.trace
    recorded = trace.model_fields_set
    calls = trace.llm_calls if "llm_calls" in recorded else None
    tokens = trace.tokens if "tokens" in recorded else None
    if provider_disabled and calls in (None, 0) and tokens in (None, 0):
        return {"calls": 0, "tokens": 0, "cost_eur": 0.0}
    if mocked:
        calls, tokens = calls or None, tokens or None
    cost = trace.est_cost_eur if "est_cost_eur" in recorded else None
    return {"calls": calls, "tokens": tokens, "cost_eur": cost}


def _run_case(folder: Path, process: Callable) -> dict:
    from vericlaim.reasoning import arbiter

    record = {"case_id": folder.name, "label": None, "decision": None, "failure": None,
              "timings_ms": {}, "llm_usage": {}, "mock_explanation_calls": 0, "model_mode": "configured",
              "draft_citation_checks": 0, "rejected_draft_citations": 0, "invalid_final_citations": None}
    valid_explanation = arbiter._valid_explanation

    def check_draft(*args, **kwargs):
        valid = valid_explanation(*args, **kwargs)
        record["draft_citation_checks"] += 1
        record["rejected_draft_citations"] += int(not valid)
        return valid

    stage = "label"
    try:
        label = _read_label(folder / "label.json")
        record["label"] = label
        stage = "pipeline"
        provider_disabled = not (config.LLM_MODEL or config.VLM_MODEL) or label["scenario"] == "llm_disabled"
        with ExitStack() as stack:
            stack.enter_context(patch.object(arbiter, "_valid_explanation", check_draft))
            if label["scenario"] == "llm_disabled":
                record["model_mode"] = "disabled"
                stack.enter_context(patch.object(config, "LLM_MODEL", ""))
                stack.enter_context(patch.object(config, "VLM_MODEL", ""))
                stack.enter_context(patch.dict(os.environ, {"LLM_MODEL": "", "VLM_MODEL": ""}))
            elif label["scenario"] == "invented_citation":
                def invented(_prompt, schema):
                    record["mock_explanation_calls"] += 1
                    return schema(explanation="Référence proposée [ev-eval-invented]."), {
                        "calls": 0, "tokens": 0, "ms": 0,
                    }

                record["model_mode"] = "mocked_explanation"
                stack.enter_context(patch.object(arbiter, "config", SimpleNamespace(LLM_MODEL="eval/mock")))
                stack.enter_context(patch.object(arbiter, "llm", SimpleNamespace(complete_json=invented)))

            started = perf_counter()
            try:
                result = process(folder)
                if inspect.isawaitable(result):
                    result = asyncio.run(_await_decision(result))
            finally:
                record["timings_ms"]["runner_wall"] = (perf_counter() - started) * 1000

        decision, store = result if isinstance(result, tuple) else (result, None)
        if not isinstance(decision, Decision) or (store is not None and not isinstance(store, EvidenceStore)):
            raise TypeError("A5 did not return a Decision and optional EvidenceStore")
        output = decision.to_output()
        json.dumps(output, allow_nan=False)
        timings = dict(decision.trace.timings_ms)
        mocked = bool(record["mock_explanation_calls"])
        if mocked:
            timings.pop("llm_explanation", None)
        record["timings_ms"].update(timings)
        record["llm_usage"] = _usage(decision, provider_disabled=provider_disabled, mocked=mocked)
        record["decision"] = output
        if store is not None:
            stage = "citation_validation"
            candidates = {*decision.citations, *citation_candidates(decision.explanation),
                          *citation_candidates(decision.letter_draft)}
            record["invalid_final_citations"] = sorted(validate_citations(candidates, store, load_clauses()))
    except Exception as exc:
        record["failure"] = {"stage": stage, "type": type(exc).__name__}
    expected_errors = set((record["label"] or {}).get("expected_error_states", []))
    observed_errors = (record["decision"] or {}).get("error_states", [])
    record["missing_expected_errors"] = sorted(expected_errors.difference(observed_errors))
    return record


def _write(path: Path, text: str) -> None:
    """Replace a report or case outcome only after its complete contents are written."""
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False)
    pending = Path(temporary.name)
    try:
        with temporary:
            temporary.write(text)
        pending.replace(path)
    finally:
        pending.unlink(missing_ok=True)


def run_split(
    split: str, *, cases_dir: Path = CASES_DIR, results_dir: Path = config.RESULTS_DIR,
    processor: Callable | None = None,
) -> dict:
    """Run every selected case, write its outcome, and update the combined reports."""
    if split not in {"dev", "test"}:
        raise ValueError("Evaluation split must be dev or test")
    processor = _load_processor() if processor is None else processor
    manifest_path = cases_dir / "split.json"
    manifest = (json.loads(manifest_path.read_text(encoding="utf-8")) if manifest_path.exists()
                else generate_cases(cases_dir))
    case_ids = manifest[split]
    if (not case_ids or not all(isinstance(case_id, str) and _CASE_ID.fullmatch(case_id) for case_id in case_ids)
            or len(case_ids) != len(set(case_ids))):
        raise ValueError(f"Invalid case IDs in the {split} manifest")

    records = []
    for case_id in case_ids:
        record = _run_case(cases_dir / case_id, processor)
        _write(results_dir / "eval" / split / f"{case_id}.json",
               json.dumps(record, ensure_ascii=False, indent=2, allow_nan=False) + "\n")
        records.append(record)

    configuration = {
        "seed": manifest["seed"], "llm_model": config.LLM_MODEL or "disabled",
        "vlm_model": config.VLM_MODEL or "disabled", "python": platform.python_version(),
        "system": platform.system(), "architecture": platform.machine() or None,
        "processor": platform.processor() or None, "logical_cpus": os.cpu_count(),
        "verified_local_only": not (config.LLM_MODEL or config.VLM_MODEL) and all(
            record["llm_usage"].get("calls") in (None, 0) and record["llm_usage"].get("tokens") in (None, 0)
            for record in records
        ),
    }
    result = {"configuration": configuration, "metrics": summarize(records)}
    report_path = results_dir / "eval-report.json"
    report = json.loads(report_path.read_text(encoding="utf-8")) if report_path.exists() else {"splits": {}}
    report["splits"][split] = result
    _write(report_path, json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False) + "\n")
    _write(results_dir / "eval-report.md", render_markdown(report))
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--split", choices=("dev", "test"), required=True)
    args = parser.parse_args()
    try:
        result = run_split(args.split)
    except RuntimeError as exc:
        parser.exit(1, f"Evaluation blocked. {exc}\n")
    metrics = result["metrics"]
    print(f"{args.split}: {metrics['returned_decisions']}/{metrics['selected_cases']} decisions, "
          f"{len(metrics['failures'])} failures. Reports in {config.RESULTS_DIR}.")
