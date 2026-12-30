"""Tables (architecture.md section 3), seeding and the daily clean-up.

All queries go through SQLAlchemy, so values are always passed as parameters.
"""
from __future__ import annotations

from datetime import date, datetime, timedelta, timezone

from sqlalchemy import Date, DateTime, Float, ForeignKey, Integer, String, Text, create_engine, delete, func, select
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, sessionmaker

from data.catalog import CATEGORIES, DISCOUNTS, PRODUCTS

from .config import RETENTION_DAYS, settings


def utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


class Base(DeclarativeBase):
    pass


class Category(Base):
    __tablename__ = "categories"
    id: Mapped[str] = mapped_column(String(20), primary_key=True)
    name: Mapped[str] = mapped_column(String(60))
    name_en: Mapped[str] = mapped_column(String(60))


class Product(Base):
    __tablename__ = "products"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(80), unique=True)
    name_en: Mapped[str] = mapped_column(String(80))
    type: Mapped[str] = mapped_column(String(20))
    price: Mapped[float] = mapped_column(Float)
    cost_price: Mapped[float] = mapped_column(Float)  # never leaves the server
    stock: Mapped[int] = mapped_column(Integer)
    expiry: Mapped[date] = mapped_column(Date)
    use: Mapped[str] = mapped_column(Text)
    use_en: Mapped[str] = mapped_column(Text)
    min_age_months: Mapped[int | None] = mapped_column(Integer, nullable=True)


class ProductCategory(Base):
    __tablename__ = "product_categories"
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id"), primary_key=True)
    category_id: Mapped[str] = mapped_column(ForeignKey("categories.id"), primary_key=True)


class Discount(Base):
    __tablename__ = "discounts"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    percent: Mapped[int] = mapped_column(Integer)
    product_id: Mapped[int | None] = mapped_column(ForeignKey("products.id"), nullable=True)
    category_id: Mapped[str | None] = mapped_column(ForeignKey("categories.id"), nullable=True)
    ends: Mapped[date] = mapped_column(Date)


class Message(Base):
    """A chat line. `session` is a one-way hash, not linked to any person."""

    __tablename__ = "messages"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    session: Mapped[str] = mapped_column(String(64), index=True)
    role: Mapped[str] = mapped_column(String(10))
    text: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, index=True)


class Hit(Base):
    """One row per message sent or wrong password, for the hourly limits."""

    __tablename__ = "hits"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    kind: Mapped[str] = mapped_column(String(10))  # "message" | "password"
    session: Mapped[str] = mapped_column(String(64), default="")
    address: Mapped[str] = mapped_column(String(64), index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, index=True)


class Usage(Base):
    __tablename__ = "usage"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    input_tokens: Mapped[int] = mapped_column(Integer, default=0)
    output_tokens: Mapped[int] = mapped_column(Integer, default=0)
    cost_usd: Mapped[float] = mapped_column(Float, default=0.0)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, index=True)


class SecurityEvent(Base):
    """What was blocked and when. Never the content of the message."""

    __tablename__ = "security_events"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    kind: Mapped[str] = mapped_column(String(10))  # "link" | "file" | "login"
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


engine = create_engine(
    settings.database_url, pool_pre_ping=True,
    **({"connect_args": {"check_same_thread": False}} if settings.database_url.startswith("sqlite") else {}),
)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


def get_db():
    with SessionLocal() as db:
        yield db


def init_db() -> None:
    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        if not db.scalar(select(func.count()).select_from(Product)):
            _seed(db)
        purge_old(db)


def _seed(db: Session) -> None:
    db.add_all(Category(id=i, name=he, name_en=en) for i, he, en in CATEGORIES)
    by_name: dict[str, Product] = {}
    for name, name_en, kind, cats, price, cost, stock, expiry, use, use_en, age in PRODUCTS:
        product = Product(name=name, name_en=name_en, type=kind, price=price, cost_price=cost, stock=stock,
                          expiry=date.fromisoformat(expiry), use=use, use_en=use_en, min_age_months=age)
        db.add(product)
        db.flush()
        by_name[name] = product
        db.add_all(ProductCategory(product_id=product.id, category_id=c) for c in cats)
    for name, category, percent, ends in DISCOUNTS:
        db.add(Discount(percent=percent, product_id=by_name[name].id if name else None,
                        category_id=category, ends=date.fromisoformat(ends)))
    db.commit()


def purge_old(db: Session) -> None:
    """Chats are kept 30 days (spec.md section 7)."""
    limit = utcnow() - timedelta(days=RETENTION_DAYS)
    for table in (Message, Hit):
        db.execute(delete(table).where(table.created_at < limit))
    db.commit()
