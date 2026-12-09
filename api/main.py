"""VeriClaim API.   uvicorn api.main:app --reload

POST /claims/process   multipart: `claim` (JSON string) + `files` (attachments) -> Decision JSON
GET  /claims/{id}      stored Decision from results/
GET  /health
Bad input -> 422 with a reason, never 500.
"""
from __future__ import annotations

import json
import re
import tempfile
from pathlib import Path

from fastapi import FastAPI, File, Form, HTTPException, UploadFile

from vericlaim import config, orchestrator
from vericlaim.ingestion import load_folder
from vericlaim.ingestion.validate import ALLOWED_EXTENSIONS
from vericlaim.models import ErrorState

MAX_FILES = 10
MAX_FILE_BYTES = 10 * 1024 * 1024
CLAIM_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]{0,63}$")  # also keeps results/<id>.json inside results/

app = FastAPI(title="VeriClaim", version="0.1")


def _422(reason: str, issues: list[dict] | None = None) -> HTTPException:
    return HTTPException(status_code=422, detail={"reason": reason, "issues": issues or []})


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "llm_enabled": bool(config.LLM_MODEL)}


def _save_upload(f: UploadFile, folder: Path, used: set[str]) -> str:
    name = Path((f.filename or "").replace("\\", "/")).name  # strip any directory part
    if not name or name.startswith("."):
        raise _422("upload without a usable file name")
    if Path(name).suffix.lower() not in ALLOWED_EXTENSIONS - {".json"}:
        raise _422(f"file type not allowed: {name}")
    if name in used or name == "claim.json":
        raise _422(f"duplicate or reserved file name: {name}")
    data = f.file.read(MAX_FILE_BYTES + 1)
    if len(data) > MAX_FILE_BYTES:
        raise _422(f"file too large (> {MAX_FILE_BYTES // 1024 // 1024} MB): {name}")
    (folder / name).write_bytes(data)
    used.add(name)
    return name


@app.post("/claims/process")
def process_claim(claim: str = Form(..., description="claim JSON"),
                  files: list[UploadFile] = File(default_factory=list)) -> dict:
    try:
        raw = json.loads(claim)
    except json.JSONDecodeError as e:
        raise _422(f"claim is not valid JSON: {e.msg}")
    if not isinstance(raw, dict):
        raise _422("claim JSON must be an object")
    claim_id = raw.get("claim_id")
    if not isinstance(claim_id, str) or not CLAIM_ID_RE.match(claim_id):
        raise _422("claim_id is required (letters, digits, '-' or '_', max 64)")
    if len(files) > MAX_FILES:
        raise _422(f"too many files (max {MAX_FILES})")

    with tempfile.TemporaryDirectory(prefix="vericlaim-") as tmp:
        folder = Path(tmp)
        used: set[str] = set()
        raw["attachments"] = [_save_upload(f, folder, used) for f in files]  # uploads replace declared paths
        (folder / "claim.json").write_text(json.dumps(raw), encoding="utf-8")

        issues = [i for i in load_folder(folder).check() if i.state == ErrorState.invalid_input]
        if issues:
            raise _422("claim is not processable", [i.model_dump(exclude={"path"}) for i in issues])
        try:
            decision = orchestrator.process(folder)
        except Exception:  # process() is built not to raise; stay at 422/503, never an opaque 500
            raise HTTPException(status_code=503, detail={"reason": "pipeline failure"})
    orchestrator.write_result(decision)
    return decision.to_output()


@app.get("/claims/{claim_id}")
def get_claim(claim_id: str) -> dict:
    if not CLAIM_ID_RE.match(claim_id):
        raise _422("invalid claim id")
    path = config.RESULTS_DIR / f"{claim_id}.json"
    if not path.is_file():
        raise HTTPException(status_code=404, detail={"reason": f"no result for {claim_id}"})
    return json.loads(path.read_text(encoding="utf-8"))
