import json

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from api.main import app
from vericlaim import config, db

client = TestClient(app)
SAMPLE = config.DATA_DIR / "sample-claim"
CLAIM = {"claim_id": "CLM-API-001", "policy_id": "POL-SYN-AUTO-001",
         "incident": {"date": "2026-11-17", "type": "collision", "description": "Choc lateral."},
         "estimated_amount_eur": 1850}


@pytest.fixture(autouse=True)
def _isolate(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "STORAGE_DIR", tmp_path / "storage")
    monkeypatch.setattr(config, "DATABASE_URL", "")
    monkeypatch.setattr(config, "RESULTS_DIR", tmp_path)
    monkeypatch.setattr(config, "LLM_MODEL", "")
    monkeypatch.setattr(config, "VLM_MODEL", "")


def _post(claim, names=()):
    files = [("files", (n, (SAMPLE / n).read_bytes())) for n in names]
    return client.post("/api/claims", data={"claim": claim if isinstance(claim, str) else json.dumps(claim)},
                       files=files or None)


def _review(claim_id, **body):
    return client.post(f"/api/claims/{claim_id}/review", json={"reviewer": "Test", **body})


def test_seed_is_idempotent_and_detail_is_complete():
    first = client.post("/api/claims/seed").json()
    assert len(client.post("/api/claims/seed").json()) == len(first) == 4
    routes = {s["claim_id"]: s["route"] for s in first}
    assert routes["CLM-SYN-003"] == "fraud_review" and routes["CLM-SYN-004"] == "automatic"
    d = client.get("/api/claims/CLM-SYN-001").json()
    assert d["store"]["evidences"] and d["decision"]["letter_draft"] and len(d["attachments"]) == 2
    assert client.get(d["attachments"][0]["url"]).headers["content-security-policy"] == "sandbox"
    assert [e["type"] for e in d["audit"]] == ["processed"]


def test_upload_then_list_and_filter():
    r = _post(CLAIM, ["damage-left-side.svg", "repair-estimate.txt"])
    assert r.status_code == 200 and r.json()["claim_id"] == "CLM-API-001"
    assert _post(CLAIM).status_code == 409
    assert _post({**CLAIM, "claim_id": "clm-api-001"}).status_code == 409  # same folder on Windows
    assert [s["claim_id"] for s in client.get("/api/claims?q=api").json()] == ["CLM-API-001"]


@pytest.mark.parametrize("claim", ["{not json", "[1]", json.dumps({**CLAIM, "claim_id": "../evil"}),
                                   json.dumps({**CLAIM, "policy_id": "NOPE"}),
                                   json.dumps({**CLAIM, "estimated_amount_eur": -5})])
def test_bad_input_is_422(claim):
    r = _post(claim)
    assert r.status_code == 422 and isinstance(r.json()["detail"], str)


def test_bad_upload_and_unknown_ids():
    r = client.post("/api/claims", data={"claim": json.dumps(CLAIM)}, files=[("files", ("x.exe", b"MZ"))])
    assert r.status_code == 422
    assert client.get("/api/claims/CLM-NOPE").status_code == 404
    assert client.get("/api/files/CLM-NOPE/x.svg").status_code == 404


def test_review_rules_and_append_only_audit():
    client.post("/api/claims/seed")
    assert _review("CLM-SYN-002", action="override", final_decision="covered").status_code == 422
    assert _review("CLM-SYN-002", action="override", reason="long enough reason").status_code == 422
    r = _review("CLM-SYN-002", action="override", final_decision="covered", reason="long enough reason",
                eligible_amount_eur=100)
    assert r.status_code == 200 and r.json()["type"] == "overridden"
    d = client.get("/api/claims/CLM-SYN-002").json()
    assert d["summary"]["status"] == "closed" and d["decision"]["coverage_decision"] == "undetermined"
    assert len(d["audit"]) == 2
    assert _review("CLM-SYN-002", action="confirm").status_code == 409
    assert client.post("/api/claims/CLM-SYN-002/reprocess").status_code == 409  # keeps the human decision
    for statement in ("UPDATE audit_event SET actor='x'", "DELETE FROM audit_event"):
        with pytest.raises(Exception, match="append-only"), db.get_engine().begin() as conn:
            conn.execute(text(statement))


def test_reprocess_without_estimate_then_restore():
    client.post("/api/claims/seed")
    d = client.post("/api/claims/CLM-SYN-001/reprocess?drop=estimate").json()
    assert d["summary"]["route"] == "human_review" and [a["kind"] for a in d["attachments"]] == ["image"]
    d = client.post("/api/claims/CLM-SYN-001/reprocess").json()
    assert len(d["attachments"]) == 2
    assert [e["type"] for e in d["audit"]] == ["processed", "reprocessed", "reprocessed"]


def test_clauses_metrics_health():
    client.post("/api/claims/seed")
    assert [c["id"] for c in client.get("/api/clauses").json()] == [f"C-0{i}" for i in range(1, 6)]
    m = client.get("/api/metrics").json()
    assert m["live"]["automation_rate"] == 0.5 and m["eval"] is None
    assert client.get("/health").json()["version"]
