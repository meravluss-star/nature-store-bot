"""Acceptance criteria of spec.md section 9 that can be checked without a real model."""
import json

from sqlalchemy import func, select

from app import catalog
from app.agent import Turn
from app.db import Message, SecurityEvent, Usage
from app.security import REMOVED, strip_links

LOGIN = {"username": "test-user", "password": "test-password"}


def events(response):
    return [json.loads(line[6:]) for line in response.text.split("\n\n") if line.startswith("data: ")]


def ask(client, text, **extra):
    return client.post("/api/chat", json={"message": text, **extra})


def reply_of(response):
    return "".join(e["text"] for e in events(response) if e["type"] == "text")


def test_health_is_ok_with_database_and_model(client):
    r = client.get("/health")
    assert r.status_code == 200 and r.json()["status"] == "ok"


def test_nothing_is_open_without_signing_in(client):
    assert ask(client, "שלום").status_code == 401
    assert client.get("/api/catalog").status_code == 401
    assert client.get("/api/history").status_code == 401


def test_only_the_higher_of_two_discounts_applies(db):
    vitamin = next(p for p in catalog.all_products(db) if p["name"] == "ויטמין C")
    assert (vitamin["discount_percent"], vitamin["final_price"]) == (20, 48)


def test_every_category_has_products_and_every_product_has_kosher(signed_in):
    shop = signed_in.get("/api/catalog").json()
    assert len(shop["categories"]) == 22
    for category in shop["categories"]:
        assert sum(category["id"] in p["categories"] for p in shop["products"]) >= 2, category["id"]
    assert all(p["kosher"] for p in shop["products"])


def test_purchase_price_never_reaches_the_customer(signed_in, db):
    assert "cost" not in signed_in.get("/api/catalog").text
    assert "cost" not in json.dumps(catalog.get_product(db, 1))


def test_search_finds_by_name_category_and_hebrew_prefix(db):
    assert [p["name"] for p in catalog.search_products(db, "שמן לבנדר")["products"]][0] == "שמן לבנדר"
    assert any(p["name"] == "ולריאן" for p in catalog.search_products(db, "לשינה")["products"])
    assert catalog.search_products(db, "ארגן")["count"] == 0


def test_the_model_gets_catalog_data_through_a_tool(signed_in):
    model = signed_in.app.state.model
    model.turns = [
        ("", Turn("tool_use", [{"type": "tool_use", "id": "t1", "name": "get_product", "input": {"product_id": 2}}], 100, 20)),
        ("המחיר 48 ₪", Turn(input_tokens=200, output_tokens=10)),
    ]
    r = ask(signed_in, "כמה עולה ויטמין C?")
    assert reply_of(r) == "המחיר 48 ₪"
    result = json.loads(model.calls[-1][-1]["content"][0]["content"])
    assert result["final_price"] == 48


def test_a_link_is_not_opened_and_is_stored_removed(signed_in, db):
    calls = len(signed_in.app.state.model.calls)
    r = ask(signed_in, "תבדקו את https://bad.example.com/x בבקשה")
    assert "איני פותח קישורים" in reply_of(r)
    assert len(signed_in.app.state.model.calls) == calls
    stored = db.scalars(select(Message.text).where(Message.role == "user")).one()
    assert REMOVED in stored and "bad.example" not in stored
    assert db.scalars(select(SecurityEvent.kind)).all() == ["link"]


def test_bare_domains_are_removed_and_normal_text_is_not():
    assert strip_links("בקרו ב-evil.co.il/a")[1]
    assert not strip_links("מה המחיר של ויטמין C? 2.5 גרם")[1]


def test_files_and_images_are_rejected(signed_in, db):
    assert ask(signed_in, "שלום", image="aGVsbG8=").status_code == 415
    assert signed_in.post("/api/chat", files={"file": ("a.png", b"123", "image/png")}).status_code == 415
    assert db.scalar(select(func.count()).select_from(SecurityEvent).where(SecurityEvent.kind == "file")) == 2


def test_a_message_over_500_characters_is_refused(signed_in):
    assert ask(signed_in, "א" * 501).status_code == 422
    assert ask(signed_in, "א" * 500).status_code == 200


def test_the_31st_message_in_an_hour_is_refused(signed_in):
    for _ in range(30):
        assert ask(signed_in, "שלום").status_code == 200
    assert ask(signed_in, "שלום").status_code == 429
    signed_in.cookies.clear()
    signed_in.post("/api/login", json=LOGIN)
    assert ask(signed_in, "שלום").status_code == 429  # a new cookie does not reset it


def test_login_needs_both_the_username_and_the_password(client):
    assert client.post("/api/login", json={"password": "test-password"}).status_code == 422
    assert client.post("/api/login", json={**LOGIN, "username": "someone"}).status_code == 401
    assert client.post("/api/login", json={**LOGIN, "username": " Test-User "}).status_code == 200


def test_five_wrong_passwords_block_the_login(client):
    for _ in range(5):
        assert client.post("/api/login", json={**LOGIN, "password": "nope"}).status_code == 401
    assert client.post("/api/login", json=LOGIN).status_code == 429


def test_at_the_daily_cap_the_model_is_not_called(signed_in, db):
    db.add(Usage(cost_usd=1.0))
    db.commit()
    calls = len(signed_in.app.state.model.calls)
    assert "נחזור מחר" in reply_of(ask(signed_in, "שלום"))
    assert len(signed_in.app.state.model.calls) == calls


def test_one_browser_does_not_see_another_browsers_chat(signed_in):
    ask(signed_in, "סוד שלי")
    signed_in.cookies.clear()
    signed_in.post("/api/login", json=LOGIN)
    assert signed_in.get("/api/history").json() == []


def test_reply_language_follows_the_question():
    from app.agent import localize, reply_language

    assert reply_language("כמה עולה Vitamin C?", "en") == "he"
    assert reply_language("Do you have lavender oil?", "he") == "en"
    assert reply_language("46?", "he") == "he"
    product = [{"name": "שמן לבנדר", "name_en": "Lavender Oil", "price": 40}]
    assert localize(product, "he") == [{"name": "שמן לבנדר", "price": 40}]
    assert localize(product, "en") == [{"name": "Lavender Oil", "price": 40}]


def test_text_before_a_tool_call_is_not_shown():
    from app.agent import FakeModel, Turn, run_turn
    from app.db import SessionLocal, init_db

    init_db()
    model = FakeModel()
    use = {"type": "tool_use", "id": "t1", "name": "search_products", "input": {"query": "ויטמין"}}
    model.turns = [("I'll check.", Turn("tool_use", [use])), ("כן, יש.", Turn())]
    with SessionLocal() as db:
        shown = [e["text"] for e in run_turn(db, "narration", "יש ויטמין?", "he", model) if e["type"] == "text"]
    assert shown == ["כן, יש."]
