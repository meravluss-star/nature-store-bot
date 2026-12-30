"""The API and the page. One service does both."""
from __future__ import annotations

import json
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException, Request, Response
from fastapi.responses import FileResponse, JSONResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field, ValidationError
from sqlalchemy import delete, select, text
from sqlalchemy.orm import Session

from . import catalog, security
from .agent import get_model, run_turn, reply_language
from .config import DAILY_CAP_USD, MAX_MESSAGE_CHARS, ROOT, settings
from .db import Message, SessionLocal, get_db, init_db, purge_old

MAX_BODY_BYTES = 4096

REPLIES = {
    "link": {"he": "מטעמי אבטחה איני פותח קישורים. אפשר לשאול אותי בלי הקישור.", "en": "For security reasons I don't open links. Please ask without the link."},
    "cap": {"he": "נחזור מחר. מכסת השאלות של היום הסתיימה.", "en": "We'll be back tomorrow. Today's quota is used up."},
}

HEADERS = {
    "Content-Security-Policy": "default-src 'self'; style-src 'self' https://fonts.googleapis.com; font-src https://fonts.gstatic.com; frame-ancestors 'none'",
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "no-referrer",
}


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    app.state.model = get_model()
    yield


app = FastAPI(title="בריאותי באחריותי", lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)
app.mount("/static", StaticFiles(directory=ROOT / "static"), name="static")


@app.middleware("http")
async def security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers.update(HEADERS)
    if settings.is_production:
        response.headers["Strict-Transport-Security"] = "max-age=31536000"
    return response


class LoginIn(BaseModel):
    username: str = Field(min_length=1, max_length=100)
    password: str = Field(min_length=1, max_length=200)


class ChatIn(BaseModel):
    """Text only. Any other field (an image, a file) is refused."""

    model_config = ConfigDict(extra="forbid")
    message: str = Field(min_length=1, max_length=MAX_MESSAGE_CHARS)
    lang: str = Field(default="he", pattern="^(he|en)$")


@app.get("/", include_in_schema=False)
def index():
    return FileResponse(ROOT / "static" / "index.html")


@app.get("/health")
def health(db: Session = Depends(get_db)):
    problems = []
    try:
        db.execute(text("SELECT 1"))
    except Exception as exc:  # noqa: BLE001
        problems.append(f"db: {type(exc).__name__}")
    if settings.model_provider == "anthropic" and not settings.api_key:
        problems.append("ANTHROPIC_API_KEY missing")
    return JSONResponse({"status": "degraded" if problems else "ok", "problems": problems}, 503 if problems else 200)


@app.post("/api/login")
def login(payload: LoginIn, request: Request, response: Response, db: Session = Depends(get_db)):
    security.check_login(db, payload.username, payload.password, security.client_address(request))
    purge_old(db)
    response.set_cookie(security.COOKIE, security.new_token(), httponly=True, samesite="strict",
                        secure=settings.is_production, max_age=security.SESSION_SECONDS)
    return {"ok": True}


@app.post("/api/logout")
def logout(response: Response):
    response.delete_cookie(security.COOKIE)
    return {"ok": True}


@app.get("/api/history")
def get_history(request: Request, db: Session = Depends(get_db)):
    session = security.session_of(request)
    rows = db.scalars(select(Message).where(Message.session == session).order_by(Message.id))
    return [{"role": m.role, "text": m.text} for m in rows]


@app.delete("/api/history")
def clear_history(request: Request, db: Session = Depends(get_db)):
    db.execute(delete(Message).where(Message.session == security.session_of(request)))
    db.commit()
    return {"ok": True}


@app.get("/api/catalog")
def get_catalog(request: Request, db: Session = Depends(get_db)):
    security.session_of(request)
    return {"categories": catalog.categories(db), "products": catalog.all_products(db)}


def _events(events: list[dict]):
    for event in events:
        yield f"data: {json.dumps(event, ensure_ascii=False)}\n\n"


@app.post("/api/chat")
async def chat(request: Request, db: Session = Depends(get_db)):
    session = security.session_of(request)
    is_json = request.headers.get("content-type", "").startswith("application/json")
    raw = await request.body() if is_json else b""
    try:
        if not is_json or len(raw) > MAX_BODY_BYTES:
            security.log_event(db, "file")
            raise HTTPException(415, "text_only")
        payload = ChatIn.model_validate_json(raw)
    except ValidationError as exc:
        if any(e["type"] == "extra_forbidden" for e in exc.errors()):
            security.log_event(db, "file")
            raise HTTPException(415, "text_only") from None
        raise HTTPException(422, "bad_message") from None
    message = payload.message.strip()
    if not message:
        raise HTTPException(422, "bad_message")
    security.count_message(db, session, security.client_address(request))

    cleaned, had_link = security.strip_links(message)
    lang = reply_language(cleaned, payload.lang)
    reason = "link" if had_link else "cap" if security.spent_today(db) >= DAILY_CAP_USD else None
    if reason:  # answered by the code: the model is not called
        answer = REPLIES[reason][lang]
        if had_link:
            security.log_event(db, "link")
        db.add_all([Message(session=session, role="user", text=cleaned), Message(session=session, role="assistant", text=answer)])
        db.commit()
        return StreamingResponse(_events([{"type": "text", "text": answer}, {"type": "done"}]), media_type="text/event-stream")

    model = request.app.state.model

    def stream():
        with SessionLocal() as own:  # the request's session may close before the stream ends
            for event in run_turn(own, session, message, lang, model):
                yield from _events([event])

    return StreamingResponse(stream(), media_type="text/event-stream",
                             headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})
