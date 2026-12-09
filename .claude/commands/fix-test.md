---
description: Minimal fix for a failing test
argument-hint: <test path or name>
---
Run `pytest -q $ARGUMENTS -x 2>&1 | tail -30`.
Open only the failing test function and the function it calls (use line ranges, not whole files).
Make the smallest edit that fixes the cause; never weaken the test or change models.py/fixtures without asking.
Re-run the same command. Reply: cause in 1 line, file:line changed, result.
