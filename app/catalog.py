"""Reading the catalog. Prices and discounts are computed here, never by the model."""
from __future__ import annotations

from datetime import datetime
from zoneinfo import ZoneInfo

from sqlalchemy import select
from sqlalchemy.orm import Session

from data.catalog import CONSULT_CATEGORIES

from .config import TIMEZONE
from .db import Category, Discount, Product, ProductCategory

CONSULT_NOTE = {"he": "יש להתייעץ עם רופא, רוקח או מטפל בתחום", "en": "Consult a doctor, pharmacist or qualified practitioner"}


def today():
    return datetime.now(ZoneInfo(TIMEZONE)).date()


def categories(db: Session) -> list[dict]:
    return [{"id": c.id, "name": c.name, "name_en": c.name_en} for c in db.scalars(select(Category))]


def _views(db: Session, products: list[Product]) -> list[dict]:
    """What a customer may see. The purchase price is left out on purpose."""
    cats = {c["id"]: c for c in categories(db)}
    links: dict[int, list[str]] = {}
    for link in db.scalars(select(ProductCategory)):
        links.setdefault(link.product_id, []).append(link.category_id)
    active = db.scalars(select(Discount).where(Discount.ends >= today())).all()
    out = []
    for p in products:
        mine = links.get(p.id, [])
        # The highest discount wins; discounts are never added together.
        percent = max((d.percent for d in active if d.product_id == p.id or d.category_id in mine), default=0)
        view = {
            "id": p.id, "name": p.name, "name_en": p.name_en, "type": p.type, "use": p.use, "use_en": p.use_en,
            "categories": mine, "category_names": [cats[c]["name"] for c in mine],
            "category_names_en": [cats[c]["name_en"] for c in mine],
            "price": p.price, "discount_percent": percent, "final_price": round(p.price * (100 - percent) / 100, 2),
            "stock": p.stock, "available": p.stock > 0, "currency": "ILS",
            "kosher": f"כשר, אישור בדוי מס' BB-{100 + p.id}", "kosher_en": f"Kosher, fictional certificate BB-{100 + p.id}",
        }
        if p.min_age_months:
            view["min_age_months"] = p.min_age_months
        if CONSULT_CATEGORIES & set(mine):
            view["consult_note"], view["consult_note_en"] = CONSULT_NOTE["he"], CONSULT_NOTE["en"]
        out.append(view)
    return out


def all_products(db: Session) -> list[dict]:
    return _views(db, db.scalars(select(Product).order_by(Product.id)).all())


def _variants(word: str) -> list[str]:
    """Hebrew joins "the", "to", "for" to the word: try it with and without the first letter."""
    return [word, word[1:]] if len(word) > 3 and word[0] in "הלבומשכ" else [word]


def search_products(db: Session, query: str = "", category: str = "", on_sale: bool = False) -> dict:
    items = all_products(db)
    if category:
        items = [p for p in items if category in p["categories"]]
    if on_sale:
        items = [p for p in items if p["discount_percent"]]
    words = [w for w in query.lower().replace("?", " ").split() if len(w) > 1]
    if words:
        def score(p: dict) -> int:
            name = f"{p['name']} {p['name_en']}".lower()
            rest = " ".join([p["use"], p["use_en"], *p["category_names"], *p["category_names_en"]]).lower()
            return sum(3 if any(v in name for v in _variants(w)) else 1 if any(v in rest for v in _variants(w)) else 0
                       for w in words)

        scored = [(score(p), p) for p in items]
        best = max((s for s, _ in scored), default=0)
        # A name match beats products that only mention one of the words.
        items = [p for s, p in scored if s and s >= min(best, 3)]
    short = [{k: p[k] for k in ("id", "name", "name_en", "price", "discount_percent", "final_price", "available")} for p in items]
    return {"count": len(short), "products": short[:12]}


def get_product(db: Session, product_id: int) -> dict:
    product = db.get(Product, product_id)
    if product is None:
        return {"error": "no such product"}
    return _views(db, [product])[0]
