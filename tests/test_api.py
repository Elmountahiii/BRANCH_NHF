import json
import os
import shutil
from concurrent.futures import ThreadPoolExecutor
from threading import Event

import pymupdf
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlmodel import Session, SQLModel, select

from api.auth import set_password
from api.main import app
from vericlaim import config, db, orchestrator
from vericlaim.ingestion import load_case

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
    policy = next(e for e in d["store"]["evidences"] if e["evidence_id"] == "ev-policy-coverage")
    assert policy["attributes"]["clause_retrieval"] == {
        "retrieved_clause_ids": ["C-01", "C-05"], "applied_clause_ids": ["C-01", "C-05"],
    }
    assert client.get(d["attachments"][0]["url"]).headers["content-security-policy"] == "sandbox"
    assert [e["type"] for e in d["audit"]] == ["processed"]


def test_upload_then_list_and_filter():
    r = _post(CLAIM, ["damage-left-side.svg", "repair-estimate.txt"])
    assert r.status_code == 200 and r.json()["claim_id"] == "CLM-API-001"
    assert _post(CLAIM).status_code == 409
    assert _post({**CLAIM, "claim_id": "clm-api-001"}).status_code == 409
    assert [s["claim_id"] for s in client.get("/api/claims?q=api").json()] == ["CLM-API-001"]


def _post_scanned_pdf():
    scanned = config.ROOT / "tests" / "fixtures" / "docs" / "repair-estimate-scanned.pdf"
    with pymupdf.open(scanned) as raster, pymupdf.open() as document:
        document.new_page().insert_text((55, 80), "Courrier du garage. Le devis se trouve à la page suivante.")
        document.insert_pdf(raster)
        data = document.tobytes()
    response = client.post("/api/claims", data={"claim": json.dumps(CLAIM)}, files=[
        ("files", ("scan.pdf", data)),
        ("files", ("damage-left-side.svg", (SAMPLE / "damage-left-side.svg").read_bytes())),
    ])
    assert response.status_code == 200
    return client.get(f"/api/claims/{CLAIM['claim_id']}").json()


@pytest.mark.skipif(not shutil.which("tesseract"), reason="tesseract not installed")
def test_upload_ocr_reads_estimate_after_native_cover_page():
    detail = _post_scanned_pdf()
    evidence = {e["evidence_id"]: e for e in detail["store"]["evidences"]}
    assert detail["decision"]["missing_evidence"] == []
    for key, (field, value) in {
        "amount": ("amount_eur", 1850), "date": ("estimate_date", "2026-11-18"), "zone": ("zone", "avant gauche"),
    }.items():
        extracted = evidence[f"ev-pdf-estimate-{key}"]
        assert extracted["attributes"][field] == value
        assert extracted["source_ref"].startswith("scan.pdf#")
        assert extracted["confidence"] == config.OCR_CONFIDENCE


def test_upload_ocr_engine_failure_is_distinct(monkeypatch):
    def unavailable(*_args, **_kwargs):
        raise OSError("OCR unavailable")
    monkeypatch.setattr("pytesseract.image_to_string", unavailable)
    decision = _post_scanned_pdf()["decision"]
    assert decision["missing_evidence"] == ["repair_estimate"]
    assert decision["route"] == "human_review"
    assert "extraction_failed" in decision["error_states"]
    assert "low_quality" not in decision["error_states"]


@pytest.mark.parametrize("reverse", [False, True])
def test_conflicting_estimate_uploads_keep_both_sources(reverse):
    estimate = (SAMPLE / "repair-estimate.txt").read_bytes()
    estimates = [("estimate-a.txt", estimate), ("estimate-b.txt", estimate.replace(b"1850 EUR", b"9000 EUR"))]
    if reverse:
        estimates.reverse()
    files = [("files", item) for item in estimates]
    files.append(("files", ("damage-left-side.svg", (SAMPLE / "damage-left-side.svg").read_bytes())))
    response = client.post("/api/claims", data={"claim": json.dumps(CLAIM)}, files=files)
    assert response.status_code == 200
    detail = client.get(f"/api/claims/{CLAIM['claim_id']}").json()
    decision = detail["decision"]
    assert (decision["coverage_decision"], decision["route"]) == ("undetermined", "human_review")
    assert decision["eligible_amount_eur"] is None and decision["missing_evidence"] == []
    assert "ev-pdf-estimate-amount" in decision["citations"]
    assert "valeurs différentes" in decision["explanation"]
    amount = next(e for e in detail["store"]["evidences"] if e["evidence_id"] == "ev-pdf-estimate-amount")
    assert "amount_eur" not in amount["attributes"]
    assert [(item["source_ref"], item["attributes"]["amount_eur"]) for item in amount["attributes"]["estimate_observations"]] == [
        ("estimate-a.txt#Montant total TTC", 1850), ("estimate-b.txt#Montant total TTC", 9000),
    ]


def test_seed_preserves_existing_claim_with_case_variant_id():
    claim_id = "clm-syn-001"
    assert _post({**CLAIM, "claim_id": claim_id}, ["repair-estimate.txt"]).status_code == 200
    seeded = client.post("/api/claims/seed").json()
    assert {claim["claim_id"] for claim in seeded} == {claim_id, "CLM-SYN-002", "CLM-SYN-003", "CLM-SYN-004"}
    detail = client.get(f"/api/claims/{claim_id}").json()
    assert [attachment["name"] for attachment in detail["attachments"]] == ["repair-estimate.txt"]


def test_upload_using_demo_id_keeps_low_confidence():
    claim = load_case("CLM-SYN-001").claim.model_dump(mode="json")
    response = _post(claim, ["damage-left-side.svg", "repair-estimate.txt"])
    assert response.status_code == 200 and response.json()["route"] == "human_review"

    detail = client.post("/api/claims/CLM-SYN-001/reprocess").json()
    assert detail["summary"]["route"] == "human_review"
    assert detail["decision"]["error_states"] == ["low_quality"]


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


def test_claim_metadata_file_is_private_regardless_of_case():
    assert _post(CLAIM).status_code == 200
    claim_id = CLAIM["claim_id"]
    metadata = config.STORAGE_DIR / claim_id / "claim.json"
    assert client.get(f"/api/files/{claim_id}/{metadata.name}").status_code == 404
    renamed = metadata.rename(metadata.with_name("CLAIM.JSON"))
    assert client.get(f"/api/files/{claim_id}/{renamed.name}").status_code == 404


def test_review_rules_and_append_only_audit():
    client.post("/api/claims/seed")
    response = _review("CLM-SYN-002", action="confirm")
    assert response.status_code == 409
    assert _review("CLM-SYN-002", action="request_documents", reason="short").status_code == 422
    assert _review("CLM-SYN-002", action="override", final_decision="covered").status_code == 422
    assert _review("CLM-SYN-002", action="override", reason="long enough reason").status_code == 422
    original = client.get("/api/claims/CLM-SYN-002").json()
    assert [event["type"] for event in original["audit"]] == ["processed"]

    response = _review("CLM-SYN-002", action="request_documents", reason="Veuillez fournir le devis.")
    assert response.status_code == 200 and response.json()["type"] == "documents_requested"
    pending = client.get("/api/claims/CLM-SYN-002").json()
    assert pending["summary"]["status"] == "in_review"
    assert pending["final_decision"] is None and pending["final_amount_eur"] is None
    assert pending["decision"] == original["decision"]

    r = _review("CLM-SYN-002", action="override", final_decision="covered", reason="long enough reason",
                eligible_amount_eur=100)
    assert r.status_code == 200 and r.json()["type"] == "overridden"
    d = client.get("/api/claims/CLM-SYN-002").json()
    assert d["summary"]["status"] == "closed"
    assert d["final_decision"] == "covered" and d["final_amount_eur"] == 100
    assert d["decision"] == original["decision"]
    assert [event["type"] for event in d["audit"]] == ["processed", "documents_requested", "overridden"]
    assert _review("CLM-SYN-002", action="confirm").status_code == 409
    assert client.post("/api/claims/CLM-SYN-002/reprocess?drop=estimate&llm=off").status_code == 409
    assert client.get("/api/claims/CLM-SYN-002").json() == d
    for statement in ("UPDATE audit_event SET actor='x'", "DELETE FROM audit_event"):
        with pytest.raises(Exception, match="append-only"), db.get_engine().begin() as conn:
            conn.execute(text(statement))


@pytest.mark.parametrize("claim_id, outcome, amount", [
    ("CLM-SYN-001", "covered", 1550), ("CLM-SYN-004", "not_covered", None),
])
def test_confirm_persists_definite_pipeline_outcome(claim_id, outcome, amount):
    client.post("/api/claims/seed")
    original = client.get(f"/api/claims/{claim_id}").json()
    assert original["summary"]["status"] == "processed"

    assert _review(claim_id, action="request_documents", reason="Veuillez fournir un justificatif.").status_code == 200
    assert client.get(f"/api/claims/{claim_id}").json()["summary"]["status"] == "in_review"
    assert _review(claim_id, action="confirm").status_code == 200
    detail = client.get(f"/api/claims/{claim_id}").json()
    assert detail["summary"]["status"] == "closed"
    assert (detail["final_decision"], detail["final_amount_eur"]) == (outcome, amount)
    assert detail["decision"] == original["decision"]


def test_rerun_cannot_overwrite_a_review_completed_in_flight(monkeypatch):
    client.post("/api/claims/seed")
    started, finish = Event(), Event()
    process = orchestrator.process_full

    def wait_for_review(*args, **kwargs):
        started.set()
        assert finish.wait(timeout=5)
        return process(*args, **kwargs)

    monkeypatch.setattr(orchestrator, "process_full", wait_for_review)
    claim_url = "/api/claims/CLM-SYN-001"
    with ThreadPoolExecutor() as executor:
        rerun = executor.submit(client.post, f"{claim_url}/reprocess?drop=estimate")
        try:
            assert started.wait(timeout=5)
            response = _review("CLM-SYN-001", action="confirm")
            assert response.status_code == 200
        finally:
            finish.set()
        assert rerun.result(timeout=5).status_code == 409

    detail = client.get(claim_url).json()
    assert detail["summary"]["status"] == "closed"
    assert detail["final_amount_eur"] == 1550
    assert [event["type"] for event in detail["audit"]] == ["processed", "confirmed"]


def test_reprocess_without_estimate_then_restore():
    client.post("/api/claims/seed")
    d = client.post("/api/claims/CLM-SYN-001/reprocess?drop=estimate").json()
    assert d["summary"]["route"] == "human_review" and [a["kind"] for a in d["attachments"]] == ["image"]
    d = client.post("/api/claims/CLM-SYN-001/reprocess").json()
    assert d["summary"]["route"] == "automatic" and d["decision"]["eligible_amount_eur"] == 1550
    assert len(d["attachments"]) == 2
    assert [e["type"] for e in d["audit"]] == ["processed", "reprocessed", "reprocessed"]


def test_reprocess_modified_seed_image_falls_back_to_metadata():
    client.post("/api/claims/seed")
    image_path = config.STORAGE_DIR / "CLM-SYN-001" / "damage-left-side.svg"
    image_path.write_bytes(image_path.read_bytes() + b"<!-- modified -->")

    detail = client.post("/api/claims/CLM-SYN-001/reprocess").json()
    assert detail["summary"]["route"] == "human_review"
    assert detail["decision"]["error_states"] == ["low_quality"]


def test_clauses_metrics_health():
    client.post("/api/claims/seed")
    assert [c["id"] for c in client.get("/api/clauses").json()] == [f"C-0{i}" for i in range(1, 6)]
    m = client.get("/api/metrics").json()
    assert m["live"]["automation_rate"] == 0.50 and m["eval"] is None
    assert client.get("/health").json()["version"]


def test_future_date_and_bad_zone_are_rejected():
    assert _post({**CLAIM, "incident": {**CLAIM["incident"], "date": "2999-01-01"}}).status_code == 422
    assert _post({**CLAIM, "photo_zones": {"nope.jpg": "avant"}}).status_code == 422


def test_photo_zone_is_kept_and_a_reused_photo_goes_to_fraud_review():
    files = ["damage-left-side.svg", "repair-estimate.txt"]
    zones = {"photo_zones": {"damage-left-side.svg": "lateral gauche"}}
    assert _post({**CLAIM, **zones}, files).json()["route"] == "human_review"  # uploaded SVG metadata has low confidence
    assert _post({**CLAIM, "claim_id": "CLM-API-002"}, files).json()["route"] == "fraud_review"
    signals = client.get("/api/claims/CLM-API-002").json()["decision"]["fraud_signals"]
    assert "photo_reused" in [s["code"] for s in signals]
    d = client.post("/api/claims/CLM-API-001/reprocess").json()
    image = next(e for e in d["store"]["evidences"] if e["source_type"] == "image")
    assert d["summary"]["route"] == "human_review"
    assert d["decision"]["error_states"] == ["low_quality"]
    assert image["attributes"]["zone"] == "lateral gauche"


def _account(name, role, email=None, password="test-pass-123", *, verified=True):
    with Session(db.get_engine()) as session:
        account = db.UserRow(name=name, role=role, email=email, salt="", password_hash="", verified=verified)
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


@pytest.mark.parametrize("legacy_account", [False, True], ids=["new", "previously-unverified"])
def test_registration_without_smtp_preserves_existing_password(monkeypatch, legacy_account):
    monkeypatch.setattr(config, "AUTH_REQUIRED", True)
    monkeypatch.setattr("api.auth.time.sleep", lambda _: None)
    email = "driver@example.test"
    if legacy_account:
        _account(email, "client", email=email, verified=False)
    else:
        assert client.post("/api/auth/register", json={"email": email, "password": "test-pass-123"}).status_code == 200

    assert client.post("/api/auth/register", json={"email": email.upper(), "password": "different-pass"}).status_code == 200
    assert _login(email, "different-pass").status_code == 401
    assert _login(email).json()["user"] == {"name": email, "role": "client"}
    assert client.get("/api/claims").json() == []


def test_register_then_see_only_own_claims_and_receive_claim_notifications(monkeypatch):
    sent = []
    monkeypatch.setattr(config, "AUTH_REQUIRED", True)
    monkeypatch.setattr(config, "SMTP_HOST", "smtp.test")
    monkeypatch.setattr(config, "APP_URL", "http://testserver")
    monkeypatch.setattr("vericlaim.mailer.send", lambda to, subject, body: sent.append((to, subject, body)))
    _account("bob", "reviewer")
    _login("bob")
    client.post("/api/claims/seed")
    client.cookies.clear()

    who = {"email": "Driver@Example.test", "password": "test-pass-123"}
    assert client.post("/api/auth/register", json=who).status_code == 200
    assert not sent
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


def test_requested_documents_stay_on_same_claim_and_notice_can_retry(monkeypatch):
    monkeypatch.setattr(config, "AUTH_REQUIRED", True)
    monkeypatch.setattr(config, "SMTP_HOST", "smtp.test")
    notices = iter([False, True])
    monkeypatch.setattr("vericlaim.mailer.send", lambda _to, subject, _body: (
        next(notices, True) if "pièces demandées" in subject else True
    ))
    owner = "owner@example.test"
    _account("reviewer", "reviewer")
    _account(owner, "client", email=owner)
    _account("other@example.test", "client", email="other@example.test")
    cid = CLAIM["claim_id"]
    claim_path = f"/api/claims/{cid}"
    estimate = (SAMPLE / "repair-estimate.txt").read_bytes()

    def submit(request_id, filename="repair-estimate.txt"):
        return client.post(f"{claim_path}/documents", data={"request_id": request_id},
                           files=[("files", (filename, estimate))])

    _login(owner)
    assert _post(CLAIM, ["damage-left-side.svg"]).status_code == 200
    assert submit(1).status_code == 409
    _login("reviewer")
    original = client.get(claim_path).json()
    assert original["decision"]["missing_evidence"] == ["repair_estimate"]
    reason = "Merci de déposer le devis de réparation."
    request = _review(cid, action="request_documents", reason=reason).json()
    request_id = request["id"]
    assert client.get(claim_path).json()["document_request"] == {
        "id": request_id, "reason": reason, "delivery": "failed", "can_retry": True,
    }
    assert submit(request_id).status_code == 403
    retry = f"{claim_path}/documents/{request_id}/retry-notice"
    assert client.post(retry).status_code == 200
    assert client.get(claim_path).json()["document_request"]["delivery"] == "sent"
    assert client.post(retry).status_code == 409

    _login("other@example.test")
    assert submit(request_id).status_code == 404
    _login(owner)
    assert client.get(claim_path).json()["document_request"] == {
        "id": request_id, "reason": reason, "delivery": None, "can_retry": False,
    }
    assert submit(request_id, "DAMAGE-LEFT-SIDE.SVG").status_code == 409
    result = submit(request_id)
    assert result.status_code == 200, result.text
    assert result.json()["document_request"] is None
    assert submit(request_id).status_code == 409
    assert client.get("/api/claims").json()[0]["claim_id"] == cid
    assert client.get(f"/api/files/{cid}/repair-estimate.txt").content == estimate

    _login("reviewer")
    detail = client.get(claim_path).json()
    assert detail["decision"]["missing_evidence"] == []
    assert detail["audit"][-1]["type"] == "documents_submitted"
    assert detail["audit"][-1]["actor"] == owner
    assert detail["audit"][-1]["payload"] == {"request_id": request_id, "files": ["repair-estimate.txt"]}
    assert detail["claim"]["attachments"] == ["damage-left-side.svg", "repair-estimate.txt"]
    with Session(db.get_engine()) as session:
        runs = session.exec(select(db.DecisionRun).where(db.DecisionRun.claim_id == cid).order_by(db.DecisionRun.id)).all()
        assert len(runs) == 2
        assert json.loads(runs[0].decision_json) == original["decision"]
        assert json.loads(runs[0].files_json) == ["damage-left-side.svg"]
    replay = client.post(f"{claim_path}/reprocess").json()
    assert replay["decision"]["missing_evidence"] == []

    pending = _review(cid, action="request_documents", reason=reason).json()
    assert _review(cid, action="override", final_decision="not_covered", reason="Décision du gestionnaire.").status_code == 200
    _login(owner)
    assert submit(pending["id"], "autre-devis.txt").status_code == 409
