"""Accounts in the database, signed session cookie, email verification and roles.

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
from urllib.parse import quote

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Request, Response
from fastapi.responses import RedirectResponse
from pydantic import BaseModel, Field
from sqlmodel import Session

from vericlaim import config, mailer
from vericlaim.db import UserRow, get_engine

ROLES = ("client", "agent", "reviewer")
COOKIE = "vericlaim_session"
EMAIL_RE = re.compile(r"^[^@\s|]+@[^@\s|]+\.[^@\s|]+$")
RESEND_AFTER_S = 60
router = APIRouter(prefix="/api/auth")
_last_mail: dict[str, float] = {}  # one verification email per address per minute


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
    return User(name=account.name, role=account.role) if account and account.verified else None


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
def register(body: Registration, tasks: BackgroundTasks):
    email = body.email.strip().lower()
    if not config.AUTH_REQUIRED or not config.SMTP_HOST:
        raise HTTPException(503, "registration is not available: login and email must be configured")
    if not EMAIL_RE.match(email):
        raise HTTPException(422, "invalid email address")
    # the same answer whether or not the address already has an account
    answer = Message(message="Si cette adresse n'a pas encore de compte, un lien de confirmation vient d'être envoyé.")
    if time.time() - _last_mail.get(email, 0) < RESEND_AFTER_S:
        return answer
    with Session(get_engine()) as db:
        account = db.get(UserRow, email)
        if account and account.verified:
            return answer
        account = account or UserRow(name=email, email=email, role="client", salt="", password_hash="")
        set_password(account, body.password)  # unverified: the newest registration wins, older links die
        token = _token("verify", email, account.password_hash[:16], config.VERIFY_LINK_HOURS)
        link = f"{config.APP_URL}/api/auth/verify?token={quote(token, safe='')}"  # mail apps cut at | and @
        db.add(account)
        db.commit()
    _last_mail[email] = time.time()
    tasks.add_task(mailer.send, email, "VeriClaim : confirmez votre adresse",
                   f"Bonjour,\n\nPour activer votre compte, ouvrez ce lien :\n{link}\n\n"
                   "Si vous n'êtes pas à l'origine de cette demande, ignorez ce message.\n\nVeriClaim")
    return answer


@router.get("/verify", operation_id="verifyEmail")
def verify(token: str):
    opened = _open_token("verify", token)
    with Session(get_engine()) as db:
        account = db.get(UserRow, opened[0]) if opened else None
        if not account or account.password_hash[:16] != opened[1]:
            raise HTTPException(400, "this link is no longer valid")
        account.verified = True
        db.add(account)
        db.commit()
    return RedirectResponse(f"{config.APP_URL}/?verified=1", status_code=303)


@router.post("/login", response_model=SessionInfo, operation_id="login")
def login(body: Credentials, response: Response):
    name = body.name.strip()
    account = _account(name.lower() if "@" in name else name)
    # hash even for an unknown name so the answer takes the same time
    given = hash_password(body.password, bytes.fromhex(account.salt) if account else b"unknown")
    if not account or not hmac.compare_digest(given, account.password_hash):
        time.sleep(1)  # slows guessing
        raise HTTPException(401, "wrong name or password")
    if not account.verified:
        raise HTTPException(403, "confirm your email address first")
    response.set_cookie(COOKIE, _token("session", account.name, "", config.SESSION_HOURS), httponly=True,
                        samesite="lax", secure=config.COOKIE_SECURE, max_age=config.SESSION_HOURS * 3600)
    return SessionInfo(login_required=True, user=User(name=account.name, role=account.role))


@router.post("/logout", response_model=SessionInfo, operation_id="logout")
def logout(response: Response):
    response.delete_cookie(COOKIE)
    return SessionInfo(login_required=config.AUTH_REQUIRED)
