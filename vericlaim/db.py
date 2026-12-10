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


_init_lock = threading.Lock()  # first requests arrive together: create the tables once


@lru_cache
def _engine(url: str):
    sqlite = url.startswith("sqlite")
    engine = create_engine(url, connect_args={"check_same_thread": False} if sqlite else {})
    SQLModel.metadata.create_all(engine)
    if sqlite:  # Postgres: revoke UPDATE/DELETE on audit_event instead
        with engine.begin() as conn:
            for op in ("UPDATE", "DELETE"):
                conn.exec_driver_sql(
                    f"CREATE TRIGGER IF NOT EXISTS audit_no_{op.lower()} BEFORE {op} ON audit_event "
                    "BEGIN SELECT RAISE(ABORT, 'audit_event is append-only'); END")
    return engine


def get_engine():
    url = config.DATABASE_URL
    if not url:
        config.STORAGE_DIR.mkdir(parents=True, exist_ok=True)
        url = f"sqlite:///{config.STORAGE_DIR / 'vericlaim.db'}"
    with _init_lock:
        return _engine(url)
