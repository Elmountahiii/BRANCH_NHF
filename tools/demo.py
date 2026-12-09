"""Run what exists of the Dev A pipeline on the 4 synthetic cases + the sample folder.

  python -m tools.demo              all cases   (or: make demo)
  python -m tools.demo CLM-SYN-003  one case    (or: make demo CASE=CLM-SYN-003)

Stages wired so far: ingestion (A1), form agent (A2), document agent (A3).
"""
from __future__ import annotations

import sys

from vericlaim.agents import document_agent, form_agent
from vericlaim.config import DATA_DIR
from vericlaim.ingestion import classify_attachment, load_case, load_folder

CASES = ["CLM-SYN-001", "CLM-SYN-002", "CLM-SYN-003", "CLM-SYN-004"]


def show(label: str, result) -> None:
    print(f"\n=== {label}")
    issues = result.check()
    for i in issues:
        print(f"  [{i.state.value}] {i.code}: {i.message}")
    if not issues:
        print("  ingestion: ok")

    evidences = form_agent.run(result.claim, result.policy, result.claim_ref, result.policy_ref)
    errors = []
    for f in result.files:
        kind = classify_attachment(f) if f.is_file() else "missing"
        print(f"  attachment {f.name}: {kind}")
        if kind == "estimate":
            evs, errs = document_agent.run(f)
            evidences += evs
            errors += errs

    for e in evidences:
        attrs = ", ".join(f"{k}={v}" for k, v in e.attributes.items() if k != "text")
        print(f"  {e.evidence_id:26s} conf={e.confidence:<4} {attrs}")
    if errors:
        print(f"  agent errors: {sorted({e.value for e in errors})}")


def main(args: list[str]) -> None:
    for claim_id in args or CASES:
        show(claim_id, load_case(claim_id))
    if not args:
        show("sample-claim folder", load_folder(DATA_DIR / "sample-claim"))
    print("\n(images: A4 not built yet)")


if __name__ == "__main__":
    main(sys.argv[1:])
