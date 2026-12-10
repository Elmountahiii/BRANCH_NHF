import json
import os

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlmodel import Session, SQLModel

from api.auth import set_password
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
    monkeypatch.setattr(config, "AUTH_REQUIRED", False)
    monkeypatch.setattr(config, "SMTP_HOST", "")
    if url := os.getenv("TEST_DATABASE_URL"):  # same tests against PostgreSQL
        monkeypatch.setattr(config, "DATABASE_URL", url)
        SQLModel.metadata.drop_all(db.get_engine())
        db._engine.cache_clear()
    client.cookies.clear()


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


def test_future_date_and_bad_zone_are_rejected():
    assert _post({**CLAIM, "incident": {**CLAIM["incident"], "date": "2999-01-01"}}).status_code == 422
    assert _post({**CLAIM, "photo_zones": {"nope.jpg": "avant"}}).status_code == 422


def test_photo_zone_is_kept_and_a_reused_photo_goes_to_fraud_review():
    files = ["damage-left-side.svg", "repair-estimate.txt"]
    zones = {"photo_zones": {"damage-left-side.svg": "lateral gauche"}}
    assert _post({**CLAIM, **zones}, files).json()["route"] == "automatic"
    assert _post({**CLAIM, "claim_id": "CLM-API-002"}, files).json()["route"] == "fraud_review"
    signals = client.get("/api/claims/CLM-API-002").json()["decision"]["fraud_signals"]
    assert "photo_reused" in [s["code"] for s in signals]
    d = client.post("/api/claims/CLM-API-001/reprocess").json()  # the first claim stays clean, zone kept
    image = next(e for e in d["store"]["evidences"] if e["source_type"] == "image")
    assert d["summary"]["route"] == "automatic" and image["attributes"]["zone"] == "lateral gauche"


def _account(name, role, email=None, password="test-pass-123"):
    with Session(db.get_engine()) as session:
        account = db.UserRow(name=name, role=role, email=email, salt="", password_hash="", verified=True)
        set_password(account, password)
        session.add(account)
        session.commit()


def _login(name, password="test-pass-123"):
    return client.post("/api/auth/login", json={"name": name, "password": password})


def test_login_and_roles(monkeypatch):
    monkeypatch.setattr("api.auth.time.sleep", lambda _: None)
    monkeypatch.setattr(config, "AUTH_REQUIRED", True)
    _account("alice", "agent")
    _account("bob", "reviewer")
    assert client.get("/api/claims").status_code == 401
    assert _login("alice", "wrong-password").status_code == 401
    assert _login("alice").json()["user"]["role"] == "agent"
    assert client.get("/api/claims").status_code == 200
    assert client.post("/api/claims/seed").status_code == 403
    _login("bob")
    client.post("/api/claims/seed")
    assert _review("CLM-SYN-001", action="confirm").json()["actor"] == "bob"  # not the typed "Test"
    client.post("/api/auth/logout")
    assert client.get("/api/claims").status_code == 401
    client.cookies.set("vericlaim_session", "bob||9999999999|forged")
    assert client.get("/api/claims").status_code == 401


def test_register_confirm_by_email_then_see_only_own_claims(monkeypatch):
    sent = []
    monkeypatch.setattr(config, "AUTH_REQUIRED", True)
    monkeypatch.setattr(config, "SMTP_HOST", "smtp.test")
    monkeypatch.setattr(config, "APP_URL", "http://testserver")
    monkeypatch.setattr("vericlaim.mailer.send", lambda to, subject, body: sent.append((to, subject, body)))
    monkeypatch.setattr("api.auth._last_mail", {})
    _account("bob", "reviewer")
    _login("bob")
    client.post("/api/claims/seed")
    client.cookies.clear()

    who = {"email": "Driver@Example.test", "password": "test-pass-123"}
    assert client.post("/api/auth/register", json=who).status_code == 200
    assert _login("driver@example.test").status_code == 403  # not confirmed yet
    link = next(word for word in sent[-1][2].split() if word.startswith("http"))
    assert not set("|@") & set(link.split("token=")[1])  # or mail apps cut the link
    assert client.get(link.replace("token=", "token=x"), follow_redirects=False).status_code == 400
    assert client.get(link, follow_redirects=False).status_code == 303
    assert _login("driver@example.test").json()["user"]["role"] == "client"

    assert client.get("/api/claims").json() == []
    assert client.get("/api/claims/CLM-SYN-001").status_code == 404
    assert client.get("/api/files/CLM-SYN-001/repair-estimate.txt").status_code == 404
    assert client.get("/api/metrics").status_code == 403
    mismatch = {**CLAIM, "estimated_amount_eur": 99000}
    r = _post(mismatch, ["damage-left-side.svg", "repair-estimate.txt"])
    assert r.json()["route"] == "human_review" and r.json()["fraud_score"] == 0  # fraud review stays internal
    assert sent[-1][0] == "driver@example.test" and "va l'examiner" in sent[-1][2]
    d = client.get("/api/claims/CLM-API-001").json()
    assert not d["decision"]["fraud_signals"] and not d["decision"]["letter_draft"]
    assert [e["source_type"] for e in d["store"]["evidences"]] == ["image"]

    _login("bob")
    assert client.get("/api/claims/CLM-API-001").json()["summary"]["route"] == "fraud_review"
    _review("CLM-API-001", action="override", final_decision="covered", reason="checked by phone",
            eligible_amount_eur=900)
    assert sent[-1][0] == "driver@example.test" and "900.00 EUR" in sent[-1][2]
    assert not any("fraud" in body.lower() for _, _, body in sent)
