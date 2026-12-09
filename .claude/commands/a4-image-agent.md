---
description: Dev A stage 4 — damage image agent (YOLO + SVG backend)
argument-hint: [yolo|vlm|svg-meta]
---
Stage A4 (Dev A). Build `vericlaim/agents/image_agent.py`. Backend focus: $ARGUMENTS (default: all).

Read only: `vericlaim/models.py`, `.claude/context/spec.md` (Evidence IDs), the first 15 lines of each `data/sample-claim/*.svg`. Do not open weights or notebooks.

Facts: `models/best.pt` = YOLOv8s-seg trained on VehiDE, classes bosse, dechirure, phare_casse, piece_manquante, rayure_peinture, trou, vitre_brisee (renamed from the reference repo's `best (1).zip`).

Build one interface `run(path) -> (Evidence | None, list[ErrorState])`, evidence id `ev-image-<file-stem>`:
- yolo: Ultralytics predict, classes + confidences; severity from total mask area ratio (<2% minor, 2-8% moderate, >8% severe); no detection -> damage_detected False.
- svg: rasterize with cairosvg, then vlm (Ollama vision model, Pydantic schema, 1 retry) if configured, else svg-meta (read <title>/<desc>, confidence 0.6). Always set attributes.backend.
- quality: tiny image or Laplacian variance below threshold -> low_quality.
- Lazy-load the model once; if ultralytics or weights missing, fall back without crashing.

Tests `tests/test_image_agent.py`: svg-meta on the left-side and front-bumper SVGs matches fixture attributes damage_detected/severity; blank PNG -> low_quality; yolo test skipped if weights absent.
Done when tests pass. Update map.md. Reply in 5 lines max.
