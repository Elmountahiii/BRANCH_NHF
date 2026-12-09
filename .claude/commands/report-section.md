---
description: Draft one section of the final PDF report from real project files
argument-hint: <architecture|datasets|models|experiments|metrics|limitations|improvements>
---
Draft report section "$ARGUMENTS" in French, max 400 words, into `docs/report/$ARGUMENTS.md`.
Sources allowed: `.claude/context/*.md`, `results/eval-report.json` (for numbers), docstrings of the relevant modules (map.md says which). Every number must come from results files; write "non mesure" if absent. Never invent results.
Reply: file path + word count.
