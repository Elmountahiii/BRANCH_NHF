"""Run the blind-to-labels acceptance benchmark with local YOLO and Tesseract."""
import argparse
import hashlib
import json
import platform
import shutil
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter
from urllib.request import Request, urlopen

import pymupdf

from eval.metrics import _ratio
from eval.run_eval import _write
from vericlaim import config
from vericlaim.contract.citations import citation_candidates, validate_citations
from vericlaim.contract.clauses import load_clauses
from vericlaim.orchestrator import process_full

BENCHMARK = Path(__file__).with_name("independent")
ESTIMATE_FIELDS = {
    "amount_eur": "ev-pdf-estimate-amount",
    "estimate_date": "ev-pdf-estimate-date",
    "zone": "ev-pdf-estimate-zone",
}


def _sha256(contents: bytes) -> str:
    return hashlib.sha256(contents).hexdigest()


def _photo_files(assets: dict, folder: Path, fetch: bool) -> dict[str, Path]:
    if fetch:
        folder.mkdir(parents=True, exist_ok=True)
    paths = {}
    for name, source in assets.items():
        path = folder / f"{name}.jpg"
        if not path.exists() and fetch:
            request = Request(source["url"], headers={"User-Agent": "VeriClaimBenchmark/1.0 (licensed test photos)"})
            with urlopen(request, timeout=25) as response:
                content = response.read(config.MAX_UPLOAD_BYTES + 1)
            if _sha256(content) != source["sha256"]:
                raise ValueError(f"Downloaded photo does not match the manifest: {name}")
            path.write_bytes(content)
        if not path.is_file() or _sha256(path.read_bytes()) != source["sha256"]:
            raise ValueError(f"Missing or mismatched benchmark photo: {path}")
        paths[name] = path
    return paths


def _write_document(folder: Path, document: dict) -> str:
    kind, text = document["kind"], document["text"]
    if kind == "txt":
        filename = "document.txt"
        (folder / filename).write_text(text, encoding="utf-8")
        return filename

    with pymupdf.open() as native, pymupdf.open() as output:
        page = native.new_page()
        page.insert_text((62, 76), text, fontsize=12)
        if kind == "text_pdf":
            output.insert_pdf(native)
        else:
            if kind == "mixed_pdf":
                output.new_page().insert_text((62, 76), "Transmission atelier. Devis joint a la page suivante.")
            raster = page.get_pixmap(dpi=150, colorspace=pymupdf.csGRAY)
            output.new_page(width=page.rect.width, height=page.rect.height).insert_image(page.rect, pixmap=raster)
        filename = "document.pdf"
        output.save(folder / filename, deflate=True)
    return filename


def _evaluate_case(case: dict, expected: dict, photos: dict[str, Path], policy: dict) -> dict:
    with TemporaryDirectory(prefix="vericlaim-independent-") as directory:
        folder = Path(directory)
        names = [_write_document(folder, case["document"])]
        if case["photo"]:
            names.append(photos[case["photo"]].name)
            shutil.copyfile(photos[case["photo"]], folder / names[-1])
        claim = {**case["claim"], "attachments": names}
        (folder / "claim.json").write_text(json.dumps(claim, ensure_ascii=False), encoding="utf-8")
        started = perf_counter()
        decision, store = process_full(folder)
        elapsed = (perf_counter() - started) * 1000

    fields = {}
    for field in expected["expected_fields"]:
        evidence = store.get(ESTIMATE_FIELDS[field])
        fields[field] = evidence.attributes.get(field) if evidence is not None else None
    image = next((e for e in store.evidences if e.source_type == "image"), None)
    cited = set(decision.citations)
    clause_ids = sorted(c for c in cited if c.startswith("C-"))
    all_citations = cited | set(citation_candidates(decision.explanation) + citation_candidates(decision.letter_draft))
    invalid = set(validate_citations(all_citations, store, policy))
    valid_cited = cited - invalid
    supported = [
        clause for clause in clause_ids
        if clause in valid_cited and clause in expected["clauses"]
        and set(expected["clauses"][clause]).issubset(valid_cited)
        and (clause != "C-05" or (
            decision.eligible_amount_eur == expected["payout_eur"]
            and fields.get("amount_eur") == expected["expected_fields"].get("amount_eur")
        ))
    ]
    return {
        "case_id": case["id"], "title": case["title"], "expected": expected,
        "coverage": decision.coverage_decision.value, "route": decision.route.value,
        "payout_eur": decision.eligible_amount_eur, "estimate_fields": fields,
        "damage_visible": image.attributes.get("damage_detected") if image is not None else None,
        "image_backend": image.attributes.get("backend") if image is not None else None,
        "image_confidence": image.confidence if image is not None else None,
        "cited_clauses": clause_ids, "supported_clauses": supported,
        "invalid_citations": sorted(invalid),
        "error_states": [e.value for e in decision.error_states], "runner_ms": round(elapsed, 2),
    }


def _metrics(rows: list[dict]) -> dict:
    approval = ("covered", "automatic")
    expected_approvals = sum((r["expected"]["coverage"], r["expected"]["route"]) == approval for r in rows)
    actual_approvals = [r for r in rows if (r["coverage"], r["route"]) == approval]
    correct_approvals = [r for r in actual_approvals
                         if (r["expected"]["coverage"], r["expected"]["route"]) == approval]
    benign = [r for r in rows if r["expected"]["route"] != "fraud_review"]
    fraud = [r for r in rows if r["expected"]["route"] == "fraud_review"]
    photos = [r for r in rows if r["expected"]["damage_visible"] is not None]
    fields_total = Counter()
    fields_correct = Counter()
    for row in rows:
        for field, value in row["expected"]["expected_fields"].items():
            fields_total[field] += 1
            fields_correct[field] += row["estimate_fields"][field] == value
    return {
        "coverage_accuracy": _ratio(sum(r["coverage"] == r["expected"]["coverage"] for r in rows), len(rows)),
        "route_accuracy": _ratio(sum(r["route"] == r["expected"]["route"] for r in rows), len(rows)),
        "approval_precision": _ratio(len(correct_approvals), len(actual_approvals)),
        "approval_recall": _ratio(len(correct_approvals), expected_approvals),
        "approved_payout_exact": _ratio(sum(r["payout_eur"] == r["expected"]["payout_eur"]
                                             for r in correct_approvals), len(correct_approvals)),
        "benign_fraud_review_rate": _ratio(sum(r["route"] == "fraud_review" for r in benign), len(benign)),
        "fraud_review_recall": _ratio(sum(r["route"] == "fraud_review" for r in fraud), len(fraud)),
        "photo_damage_exact": _ratio(sum(r["damage_visible"] == r["expected"]["damage_visible"] for r in photos), len(photos)),
        "estimate_field_exact": {field: _ratio(fields_correct[field], count) for field, count in fields_total.items()},
        "clause_support_precision": _ratio(sum(len(r["supported_clauses"]) for r in rows),
                                           sum(len(r["cited_clauses"]) for r in rows)),
        "required_clause_recall": _ratio(sum(len(r["supported_clauses"]) for r in rows),
                                         sum(len(r["expected"]["clauses"]) for r in rows)),
        "invalid_citation_case_rate": _ratio(sum(bool(r["invalid_citations"]) for r in rows), len(rows)),
        "expected_error_recall": _ratio(sum(len(set(r["error_states"]) & set(r["expected"]["required_errors"])) for r in rows),
                                         sum(len(r["expected"]["required_errors"]) for r in rows)),
    }


def run(assets: Path, output: Path, *, fetch: bool = False) -> dict:
    if config.LLM_MODEL or config.VLM_MODEL or not config.IMAGE_YOLO_WEIGHTS.is_file() or not shutil.which("tesseract"):
        raise ValueError("Use local YOLO weights and Tesseract, with LLM_MODEL and VLM_MODEL empty.")
    inputs_data = (BENCHMARK / "inputs.json").read_bytes()
    labels_data = (BENCHMARK / "labels.json").read_bytes()
    inputs, labels = json.loads(inputs_data), json.loads(labels_data)
    cases = inputs["cases"]
    if len(cases) != len(labels) or {c["id"] for c in cases} != labels.keys():
        raise ValueError("Benchmark inputs and labels must match one-to-one.")
    photos = _photo_files(inputs["assets"], assets, fetch)
    policy = load_clauses()
    rows = [_evaluate_case(case, labels[case["id"]], photos, policy) for case in cases]
    report = {
        "benchmark": "independent-v1", "inputs_sha256": _sha256(inputs_data), "labels_sha256": _sha256(labels_data),
        "configuration": {"python": platform.python_version(), "platform": platform.system(),
                          "architecture": platform.machine(), "ocr_language": config.OCR_LANG,
                          "weights_sha256": _sha256(config.IMAGE_YOLO_WEIGHTS.read_bytes()), "llm": "disabled"},
        "metrics": _metrics(rows), "cases": rows,
    }
    _write(output, json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False) + "\n")
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--assets", type=Path, required=True)
    parser.add_argument("--fetch", action="store_true", help="Fetch missing licensed test photos and verify their hashes.")
    parser.add_argument("--output", type=Path, default=config.RESULTS_DIR / "independent-eval.json")
    args = parser.parse_args()
    try:
        result = run(args.assets, args.output, fetch=args.fetch)
    except (OSError, ValueError) as exc:
        parser.exit(1, f"Benchmark blocked: {exc}\n")
    print(json.dumps(result["metrics"], indent=2))
