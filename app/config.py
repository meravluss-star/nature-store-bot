"""Settings come from environment variables: `.env` locally, Variables on Railway."""
from __future__ import annotations

import os
import re
import secrets
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# Limits (spec.md section 8).
RATE_LIMIT_PER_HOUR = 30
MAX_MESSAGE_CHARS = 500
DAILY_CAP_USD = 1.00
MAX_PASSWORD_FAILURES = 5
# Model (architecture.md section 4).
MODEL = "claude-haiku-5-5"
MAX_TOKENS = 500
HISTORY_LIMIT = 10
RETENTION_DAYS = 30
TIMEZONE = "Asia/Jerusalem"


def _load_dotenv(path: Path) -> None:
    """KEY=VALUE lines; `#` after a space starts a comment; real variables win."""
    if not path.exists():
        return
    for raw in path.read_text(encoding="utf-8-sig").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        value = value.strip()
        if value[:1] in ('"', "'"):
            value = value[1:].split(value[0], 1)[0]
        else:
            value = re.split(r"(?:^|\s)#", value, maxsplit=1)[0].strip()
        os.environ.setdefault(key.strip(), value)


_load_dotenv(ROOT / ".env")


def _env(name: str, default: str = "") -> str:
    return os.environ.get(name) or default


@dataclass(frozen=True)
class Settings:
    environment: str
    customer_username: str
    customer_password: str
    session_secret: str
    database_url: str
    api_key: str
    model_provider: str  # "anthropic" | "fake" (tests and offline demo)

    @property
    def is_production(self) -> bool:
        return self.environment == "production"


def load_settings() -> Settings:
    environment = _env("APP_ENV", "local")
    provider = _env("MODEL_PROVIDER", "anthropic")
    username = _env("CUSTOMER_USERNAME").strip()
    password = _env("CUSTOMER_PASSWORD")
    secret = _env("SESSION_SECRET")
    if environment == "production":
        missing = [n for n, v in (("CUSTOMER_USERNAME", username), ("CUSTOMER_PASSWORD", password), ("SESSION_SECRET", secret)) if not v]
        if missing:
            raise RuntimeError(f"Missing required variables in production: {', '.join(missing)}")
    url = _env("DATABASE_URL", "sqlite:///./local.db")
    for prefix in ("postgres://", "postgresql://"):
        if url.startswith(prefix):
            url = "postgresql+psycopg://" + url[len(prefix):]
    # With no name or password set nobody can sign in: there is no built-in default.
    return Settings(environment, username, password, secret or secrets.token_hex(32), url, _env("ANTHROPIC_API_KEY"), provider)


settings = load_settings()
