"""Aggregate case outcomes, keeping failures and unmeasured telemetry visible."""
from collections import Counter, defaultdict
from math import ceil, isfinite
from statistics import mean


def _ratio(numerator: int, denominator: int) -> dict:
    return {"value": numerator / denominator if denominator else None,
            "numerator": numerator, "denominator": denominator}


def _confusion(records: list[dict], field: str) -> dict:
    matrix = defaultdict(Counter)
    for record in records:
        expected = (record["label"] or {}).get(field, "unlabelled")
        observed = (record["decision"] or {}).get(field, "failed")
        matrix[expected][observed] += 1
    return {expected: {"failed": 0, **counts} for expected, counts in matrix.items()}


def _measurements(values) -> list:
    return [value for value in values if type(value) in (int, float) and isfinite(value) and value >= 0]


def _latencies(records: list[dict]) -> dict:
    steps = defaultdict(list)
    for record in records:
        for step, elapsed in record["timings_ms"].items():
            steps[step].append(elapsed)

    result = {}
    for step, values in steps.items():
        samples = sorted(_measurements(values))
        if samples:
            result[step] = {"mean_ms": mean(samples), "p95_ms": samples[ceil(0.95 * len(samples)) - 1],
                            "samples": len(samples)}
    return result


def summarize(records: list[dict]) -> dict:
    """Use all selected cases for accuracy and all labelled clauses for recall."""
    coverage = _confusion(records, "coverage_decision")
    routes = _confusion(records, "route")
    decisions = [record["decision"] for record in records if record["decision"] is not None]
    failures = [dict(case_id=record["case_id"], **record["failure"]) for record in records if record["failure"]]
    final_citations = [record["invalid_final_citations"] for record in records
                       if record.get("invalid_final_citations") is not None]
    required_count = matching_count = expected_errors = recorded_errors = 0
    tp = fp = fn = tn = failed_negatives = 0
    missing_errors = {}
    for record in records:
        label = record["label"] or {}
        decision = record["decision"] or {}
        required = set(label.get("required_citations", ()))
        required_count += len(required)
        matching_count += len(required.intersection(decision.get("citations", ())))
        errors = set(label.get("expected_error_states", ()))
        absent = errors.difference(decision.get("error_states", ()))
        expected_errors += len(errors)
        recorded_errors += len(errors) - len(absent)
        if absent:
            missing_errors[record["case_id"]] = sorted(absent)

        predicted_positive = decision.get("route") == "fraud_review"
        if label.get("fraud_label") is True:
            tp += int(predicted_positive)
            fn += int(not predicted_positive)
        elif label.get("fraud_label") is False:
            fp += int(predicted_positive)
            tn += int(bool(decision) and not predicted_positive)
            failed_negatives += int(not decision)

    llm = {}
    for field in ("calls", "tokens", "cost_eur"):
        samples = _measurements(record["llm_usage"].get(field) for record in records)
        llm[field] = {"mean_per_claim": mean(samples) if samples else None,
                      "total": sum(samples) if samples else None, "samples": len(samples)}

    def accuracy(matrix: dict) -> dict:
        return _ratio(sum(counts.get(label, 0) for label, counts in matrix.items()), len(records))

    return {
        "selected_cases": len(records), "returned_decisions": len(decisions), "failures": failures,
        "coverage_accuracy": accuracy(coverage), "coverage_confusion": coverage,
        "route_accuracy": accuracy(routes), "route_confusion": routes,
        "human_review_rate": _ratio(sum(row["route"] != "automatic" for row in decisions), len(decisions)),
        "rejected_draft_citation_rate": _ratio(sum(row.get("rejected_draft_citations", 0) for row in records),
                                               sum(row.get("draft_citation_checks", 0) for row in records)),
        "invalid_final_citation_rate": _ratio(sum(bool(ids) for ids in final_citations), len(final_citations)),
        "required_clause_recall": _ratio(matching_count, required_count),
        "expected_error_state_recall": _ratio(recorded_errors, expected_errors),
        "missing_expected_errors": missing_errors,
        "fraud": {
            "tp": tp, "fp": fp, "fn": fn, "tn": tn, "failed_negatives": failed_negatives,
            "precision": _ratio(tp, tp + fp), "recall": _ratio(tp, tp + fn),
            "f1": _ratio(2 * tp, 2 * tp + fp + fn),
        },
        "latency_ms": _latencies(records), "agent_failure_rate": None, "llm": llm,
        "mock_explanation_calls": sum(record["mock_explanation_calls"] for record in records),
    }


def _display(value: object) -> str:
    return "Unmeasured" if value is None else str(value)


def _format_ratio(metric: dict) -> str:
    if metric["value"] is None:
        return "Unmeasured"
    return f"{metric['value']:.1%} ({metric['numerator']}/{metric['denominator']})"


def _matrix_lines(title: str, matrix: dict) -> list[str]:
    columns = sorted({prediction for counts in matrix.values() for prediction in counts})
    lines = [f"### {title}", "", "| Expected / predicted | " + " | ".join(columns) + " |",
             "| " + " | ".join(["---"] * (len(columns) + 1)) + " |"]
    for expected, predictions in sorted(matrix.items()):
        lines.append("| " + " | ".join([expected, *(str(predictions.get(col, 0)) for col in columns)]) + " |")
    return [*lines, ""]


def render_markdown(report: dict) -> str:
    """Render both split reports with their independent run configurations."""
    lines = [
        "# VeriClaim pipeline evaluation", "",
        "Accuracy includes failures. Clause recall uses all required clauses. Fraud positives are expected "
        "fraud-review routes. Failures on those cases count as false negatives.", "",
        "Draft citation rejection counts rejected explanations per draft checked, including mocked attempts. "
        "The invalid final citation rate counts decisions with invalid IDs per decision checked against its "
        "evidence store and policy. The check covers the structured citations, final explanation and letter.", "",
    ]
    for split in ("dev", "test"):
        if split not in report["splits"]:
            continue
        result = report["splits"][split]
        metrics = result["metrics"]
        lines.extend([f"## {'Development' if split == 'dev' else 'Frozen test'}", "",
                      f"Returned decisions {metrics['returned_decisions']}/{metrics['selected_cases']}. "
                      f"Recorded failures {len(metrics['failures'])}.", "",
                      "| Run configuration | Value |", "| --- | --- |"])
        for name, value in result["configuration"].items():
            lines.append(f"| {name.replace('_', ' ')} | {_display(value)} |")
        lines.extend(["", "| Metric | Result |", "| --- | --- |"])
        for name in ("coverage_accuracy", "route_accuracy", "human_review_rate", "rejected_draft_citation_rate",
                     "invalid_final_citation_rate",
                     "required_clause_recall", "expected_error_state_recall"):
            lines.append(f"| {name.replace('_', ' ')} | {_format_ratio(metrics.get(name, _ratio(0, 0)))} |")
        for name in ("precision", "recall", "f1"):
            lines.append(f"| Fraud {name} | {_format_ratio(metrics['fraud'][name])} |")
        lines.extend(["| Agent failure rate | Unmeasured |", ""])
        lines.extend(_matrix_lines("Coverage confusion", metrics["coverage_confusion"]))
        lines.extend(_matrix_lines("Route confusion", metrics["route_confusion"]))
        lines.extend(["### Latency and model usage", ""])
        if metrics["latency_ms"]:
            lines.extend(["| Step | Mean (ms) | p95 (ms) | Samples |", "| --- | ---: | ---: | ---: |"])
            for step, timing in metrics["latency_ms"].items():
                lines.append(f"| {step} | {timing['mean_ms']:.2f} | {timing['p95_ms']:.2f} | {timing['samples']} |")
            lines.append("")
        else:
            lines.extend(["Latency unmeasured.", ""])
        lines.extend(["| Provider metric | Mean per claim | Total | Samples |", "| --- | ---: | ---: | ---: |"])
        for field, usage in metrics["llm"].items():
            lines.append(f"| {field.replace('_', ' ')} | {_display(usage['mean_per_claim'])} | "
                         f"{_display(usage['total'])} | {usage['samples']} |")
        lines.extend(["", f"Mock explanation calls recorded separately ({metrics['mock_explanation_calls']}).", ""])
        if result["configuration"]["verified_local_only"]:
            lines.extend(["API cost €0 for local execution. The pipeline uses local hardware.", ""])
        if metrics["failures"]:
            lines.extend(["### Case failures", ""])
            lines.extend(f"- `{failure['case_id']}` at {failure['stage']} ({failure['type']})"
                         for failure in metrics["failures"])
            lines.append("")
        if metrics["missing_expected_errors"]:
            lines.extend(["### Missing expected error states", ""])
            lines.extend(f"- `{case_id}` · {', '.join(errors)}"
                         for case_id, errors in metrics["missing_expected_errors"].items())
            lines.append("")
    return "\n".join(lines)
