import json

import pytest
from fastapi.testclient import TestClient

from api.main import app
from vericlaim import config

client = TestClient(app)
SAMPLE = config.DATA_DIR / "sample-claim"
CLAIM = {"claim_id": "CLM-API-001", "policy_id": "POL-SYN-AUTO-001",
         "incident": {"date": "2026-11-17", "type": "collision", "description": "Choc lateral."},
         "estimated_amount_eur": 1850}


@pytest.fixture(autouse=True)
def _isolate(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "RESULTS_DIR", tmp_path)
    monkeypatch.setattr(config, "LLM_MODEL", "")
    monkeypatch.setattr(config, "VLM_MODEL", "")


def _post(claim, names=()):
    files = [("files", (n, (SAMPLE / n).read_bytes())) for n in names]
    return client.post("/claims/process", data={"claim": claim if isinstance(claim, str) else json.dumps(claim)},
                       files=files or None)


def test_health():
    assert client.get("/health").json()["status"] == "ok"


def test_process_then_get():
    r = _post(CLAIM, ["damage-left-side.svg", "repair-estimate.txt"])
    assert r.status_code == 200
    body = r.json()
    assert body["claim_id"] == "CLM-API-001" and body["label"] in {"COVERED", "NOT_COVERED", "HUMAN_REVIEW"}
    assert "timings_ms" in body["trace"]
    assert client.get("/claims/CLM-API-001").json() == body


def test_process_without_files_is_a_decision_not_an_error():
    r = _post(CLAIM)
    assert r.status_code == 200 and r.json()["label"]


@pytest.mark.parametrize("claim", ["{not json", "[1, 2]", json.dumps({"policy_id": "x"}),
                                   json.dumps({**CLAIM, "claim_id": "../evil"}),
                                   json.dumps({**CLAIM, "policy_id": "NO-SUCH-POLICY"}),
                                   json.dumps({**CLAIM, "estimated_amount_eur": -5})])
def test_bad_input_is_422_with_reason(claim):
    r = _post(claim)
    assert r.status_code == 422 and r.json()["detail"]["reason"]


def test_bad_upload_is_422():
    r = client.post("/claims/process", data={"claim": json.dumps(CLAIM)},
                    files=[("files", ("malware.exe", b"MZ"))])
    assert r.status_code == 422
    r = client.post("/claims/process", data={"claim": json.dumps(CLAIM)},
                    files=[("files", ("../../x.svg", b"<svg/>"))])
    assert r.status_code in (200, 422)  # directory part is stripped, never written outside the temp dir


def test_corrupt_pdf_does_not_crash():
    r = client.post("/claims/process", data={"claim": json.dumps(CLAIM)},
                    files=[("files", ("repair-estimate.pdf", b"%PDF-1.4 garbage"))])
    assert r.status_code == 200


def test_get_unknown_and_invalid_ids():
    assert client.get("/claims/CLM-NOPE").status_code == 404
    assert client.get("/claims/bad..id").status_code == 422
