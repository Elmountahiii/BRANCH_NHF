"""Accounts in the database, signed session cookies and roles.

client: self-registered; files claims and sees only their own.
agent: reads and files all claims. reviewer: also reviews, reprocesses and loads the demo cases.
With config.AUTH_REQUIRED off (local development, tests) every route is open.
"""
from __future__ import annotations

import hashlib
import hmac
import re
import secrets
import time

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, Field
from sqlalchemy.exc import IntegrityError
from sqlmodel import Session

from vericlaim import config
from vericlaim.db import UserRow, get_engine

ROLES = ("client", "agent", "reviewer")
COOKIE = "vericlaim_session"
EMAIL_RE = re.compile(r"^[^@\s|]+@[^@\s|]+\.[^@\s|]+$")
router = APIRouter(prefix="/api/auth")


class User(BaseModel):
    name: str
    role: str


class Credentials(BaseModel):
    name: str = Field(max_length=200)
    password: str = Field(max_length=200)


class Registration(BaseModel):
    email: str = Field(max_length=200)
    password: str = Field(min_length=8, max_length=200)


class SessionInfo(BaseModel):
    login_required: bool
    user: User | None = None


class Message(BaseModel):
    message: str


def hash_password(password: str, salt: bytes) -> str:
    return hashlib.scrypt(password.encode(), salt=salt, n=2**14, r=8, p=1).hex()


def set_password(account: UserRow, password: str) -> None:
    salt = secrets.token_bytes(16)
    account.salt, account.password_hash = salt.hex(), hash_password(password, salt)


def _sign(purpose: str, payload: str) -> str:
    return hmac.new(config.SESSION_SECRET.encode(), f"{purpose}:{payload}".encode(), "sha256").hexdigest()


def _token(purpose: str, name: str, extra: str, hours: int) -> str:
    payload = f"{name}|{extra}|{int(time.time()) + hours * 3600}"
    return f"{payload}|{_sign(purpose, payload)}"


def _open_token(purpose: str, token: str) -> tuple[str, str] | None:
    payload, _, signature = token.rpartition("|")
    if not payload or not hmac.compare_digest(signature.encode(), _sign(purpose, payload).encode()):
        return None
    name, extra, expires = payload.split("|")
    return (name, extra) if int(expires) >= time.time() else None


def _account(name: str) -> UserRow | None:
    with Session(get_engine()) as db:
        return db.get(UserRow, name)


def _read_cookie(request: Request) -> User | None:
    opened = _open_token("session", request.cookies.get(COOKIE, ""))
    account = _account(opened[0]) if opened else None
    # role read each time, so removing or changing an account takes effect at once
    return User(name=account.name, role=account.role) if account else None


def current_user(request: Request) -> User | None:
    if not config.AUTH_REQUIRED:
        return None
    user = _read_cookie(request)
    if user is None:
        raise HTTPException(401, "sign in required")
    return user


def staff(user: User | None = Depends(current_user)) -> User | None:
    if user and user.role == "client":
        raise HTTPException(403, "staff only")
    return user


def reviewer(user: User | None = Depends(current_user)) -> User | None:
    if user and user.role != "reviewer":
        raise HTTPException(403, "reviewer role required")
    return user


@router.get("/me", response_model=SessionInfo, operation_id="me")
def me(request: Request):
    if not config.AUTH_REQUIRED:
        return SessionInfo(login_required=False)
    return SessionInfo(login_required=True, user=_read_cookie(request))


@router.post("/register", response_model=Message, operation_id="register")
def register(body: Registration):
    email = body.email.strip().lower()
    if not config.AUTH_REQUIRED:
        raise HTTPException(503, "registration is not available when login is disabled")
    if not EMAIL_RE.match(email):
        raise HTTPException(422, "invalid email address")
    account = UserRow(name=email, email=email, role="client", salt="", password_hash="")
    set_password(account, body.password)
    with Session(get_engine()) as db:
        db.add(account)
        try:
            db.commit()
        except IntegrityError:
            db.rollback()
            if db.get(UserRow, email) is None:
                raise
    # Use the same response for a duplicate address and keep the existing password.
    return Message(message="Vous pouvez vous connecter avec le mot de passe de votre compte.")


@router.post("/login", response_model=SessionInfo, operation_id="login")
def login(body: Credentials, response: Response):
    name = body.name.strip()
    account = _account(name.lower() if "@" in name else name)
    # hash even for an unknown name so the answer takes the same time
    given = hash_password(body.password, bytes.fromhex(account.salt) if account else b"unknown")
    if not account or not hmac.compare_digest(given, account.password_hash):
        time.sleep(1)  # slows guessing
        raise HTTPException(401, "wrong name or password")
    response.set_cookie(COOKIE, _token("session", account.name, "", config.SESSION_HOURS), httponly=True,
                        samesite="lax", secure=config.COOKIE_SECURE, max_age=config.SESSION_HOURS * 3600)
    return SessionInfo(login_required=True, user=User(name=account.name, role=account.role))


@router.post("/logout", response_model=SessionInfo, operation_id="logout")
def logout(response: Response):
    response.delete_cookie(COOKIE)
    return SessionInfo(login_required=config.AUTH_REQUIRED)
