"""Sign-in, hourly limits, the daily money cap and link removal (spec.md 7.1 and 8)."""
from __future__ import annotations

import base64
import hashlib
import hmac
import re
import secrets
import time
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from fastapi import HTTPException, Request
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from .config import MAX_PASSWORD_FAILURES, RATE_LIMIT_PER_HOUR, TIMEZONE, settings
from .db import Hit, SecurityEvent, Usage, utcnow

COOKIE = "store_session"
SESSION_SECONDS = 72 * 3600

REMOVED = "[קישור הוסר]"
_LINK = re.compile(
    r"(?i)(?:\b[a-z][a-z0-9+.\-]*://\S+|\bwww\.\S+"
    r"|(?<![@\w])(?:[a-z0-9\-]+\.)+(?:com|net|org|il|io|me|ly|ru|cn|info|biz|xyz|top|link|app|co)\b(?:/\S*)?)"
)


def strip_links(text: str) -> tuple[str, bool]:
    cleaned, count = _LINK.subn(REMOVED, text)
    return cleaned, count > 0


def keyed_hash(value: str) -> str:
    return hmac.new(settings.session_secret.encode(), value.encode(), hashlib.sha256).hexdigest()


def client_address(request: Request) -> str:
    # Behind Railway's proxy the caller is in X-Real-IP. Locally the header is ignored.
    forwarded = request.headers.get("x-real-ip") if settings.is_production else None
    return keyed_hash("ip:" + (forwarded or (request.client.host if request.client else "?")))


def log_event(db: Session, kind: str) -> None:
    db.add(SecurityEvent(kind=kind))
    db.commit()


def _recent(db: Session, kind: str, *who) -> int:
    since = utcnow() - timedelta(hours=1)
    return db.scalar(select(func.count()).select_from(Hit)
                     .where(Hit.kind == kind, Hit.created_at >= since, or_(*who))) or 0


def check_login(db: Session, username: str, candidate: str, address: str) -> None:
    if _recent(db, "password", Hit.address == address) >= MAX_PASSWORD_FAILURES:
        raise HTTPException(429, "locked")
    expected = settings.customer_password
    name = settings.customer_username
    # The name ignores case (phones capitalise the first letter); both are always compared.
    name_ok = hmac.compare_digest(username.strip().casefold().encode(), name.casefold().encode())
    password_ok = hmac.compare_digest(candidate.encode(), expected.encode())
    if not (name and expected and name_ok and password_ok):
        db.add(Hit(kind="password", address=address))
        db.commit()
        log_event(db, "login")
        raise HTTPException(401, "wrong_password")


def new_token() -> str:
    payload = f"{secrets.token_hex(16)}|{int(time.time()) + SESSION_SECONDS}"
    return base64.urlsafe_b64encode(f"{payload}|{keyed_hash(payload)}".encode()).decode()


def session_of(request: Request) -> str:
    """The hashed session id of a signed-in browser, or 401."""
    try:
        sid, expires, signature = base64.urlsafe_b64decode(request.cookies[COOKIE]).decode().split("|")
        if hmac.compare_digest(signature, keyed_hash(f"{sid}|{expires}")) and int(expires) > time.time():
            return keyed_hash("sid:" + sid)
    except Exception:  # noqa: BLE001 - any broken cookie means "not signed in"
        pass
    raise HTTPException(401, "sign_in")


def count_message(db: Session, session: str, address: str) -> None:
    """Counted per browser and per address, so clearing cookies does not reset it."""
    if _recent(db, "message", Hit.session == session, Hit.address == address) >= RATE_LIMIT_PER_HOUR:
        raise HTTPException(429, "too_many")
    db.add(Hit(kind="message", session=session, address=address))
    db.commit()


def spent_today(db: Session) -> float:
    local = datetime.now(ZoneInfo(TIMEZONE)).replace(hour=0, minute=0, second=0, microsecond=0)
    since = local.astimezone(timezone.utc).replace(tzinfo=None)
    return db.scalar(select(func.coalesce(func.sum(Usage.cost_usd), 0.0)).where(Usage.created_at >= since)) or 0.0
