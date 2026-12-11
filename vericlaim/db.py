"""SQLModel tables. audit_event is append-only: SQLite triggers refuse UPDATE and DELETE."""
from __future__ import annotations

import threading
from datetime import datetime, timezone
from functools import lru_cache

from sqlalchemy import event
from sqlmodel import Field, SQLModel, create_engine

from vericlaim import config


def utcnow() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


class UserRow(SQLModel, table=True):
    __tablename__ = "app_user"
    name: str = Field(primary_key=True)  # the email address for self-registered clients
    email: str | None = None
    role: str
    salt: str
    password_hash: str
    verified: bool = False  # legacy column retained for existing databases
    created_at: str = Field(default_factory=utcnow)


class ClaimRow(SQLModel, table=True):
    __tablename__ = "claim"
    id: str = Field(primary_key=True)
    claim_json: str
    status: str
    final_decision: str | None = None
    final_amount: float | None = None
    created_at: str = Field(default_factory=utcnow)


class DecisionRun(SQLModel, table=True):
    __tablename__ = "decision_run"
    id: int | None = Field(default=None, primary_key=True)
    claim_id: str = Field(index=True, foreign_key="claim.id")
    store_json: str
    decision_json: str
    files_json: str  # attachment names used by this run
    created_at: str = Field(default_factory=utcnow)


class AuditRow(SQLModel, table=True):
    __tablename__ = "audit_event"
    id: int | None = Field(default=None, primary_key=True)
    claim_id: str = Field(index=True, foreign_key="claim.id")
    at: str = Field(default_factory=utcnow)
    actor: str
    type: str
    payload_json: str = "{}"


class DocumentDelivery(SQLModel, table=True):
    __tablename__ = "document_delivery"
    request_id: int = Field(primary_key=True, foreign_key="audit_event.id")
    status: str = "pending"
    updated_at: str = Field(default_factory=utcnow)


_init_lock = threading.Lock()  # first requests arrive together: create the tables once


_SQLITE_APPEND_ONLY = [
    f"CREATE TRIGGER IF NOT EXISTS audit_no_{op.lower()} BEFORE {op} ON audit_event "
    "BEGIN SELECT RAISE(ABORT, 'audit_event is append-only'); END" for op in ("UPDATE", "DELETE")]
_POSTGRES_APPEND_ONLY = [
    "CREATE OR REPLACE FUNCTION audit_readonly() RETURNS trigger LANGUAGE plpgsql AS "
    "$$ BEGIN RAISE EXCEPTION 'audit_event is append-only'; END $$",
    "CREATE OR REPLACE TRIGGER audit_no_change BEFORE UPDATE OR DELETE ON audit_event "
    "FOR EACH ROW EXECUTE FUNCTION audit_readonly()",
    "CREATE OR REPLACE TRIGGER audit_no_truncate BEFORE TRUNCATE ON audit_event "
    "FOR EACH STATEMENT EXECUTE FUNCTION audit_readonly()",
]


@lru_cache
def _engine(url: str):
    sqlite = url.startswith("sqlite")
    engine = create_engine(url, connect_args={"check_same_thread": False} if sqlite else {})
    SQLModel.metadata.create_all(engine)
    with engine.begin() as conn:
        for statement in (_SQLITE_APPEND_ONLY if sqlite else _POSTGRES_APPEND_ONLY):
            conn.exec_driver_sql(statement)
    return engine


def get_engine():
    url = config.DATABASE_URL
    if not url:
        config.STORAGE_DIR.mkdir(parents=True, exist_ok=True)
        url = f"sqlite:///{config.STORAGE_DIR / 'vericlaim.db'}"
    with _init_lock:
        return _engine(url)
