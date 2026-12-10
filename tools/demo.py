"""Run the full intake-to-decision pipeline on the four reference cases.

  python -m tools.demo              all cases   (or: make demo)
  python -m tools.demo CLM-SYN-003  one case    (or: make demo CASE=CLM-SYN-003)

"""
from __future__ import annotations

import sys

from vericlaim.orchestrator import process

CASES = ["CLM-SYN-001", "CLM-SYN-002", "CLM-SYN-003", "CLM-SYN-004"]


def main(args: list[str]) -> None:
    for target in args or CASES:
        decision = process(target)
        print(f"{decision.claim_id} {decision.coverage_decision.value} "
              f"route={decision.route.value} fraud_risk={decision.fraud_risk}")
        if decision.eligible_amount_eur is not None:
            print(f"  Eligible amount {decision.eligible_amount_eur:,.2f} EUR")
        print(f"  {decision.explanation}")


if __name__ == "__main__":
    main(sys.argv[1:])
