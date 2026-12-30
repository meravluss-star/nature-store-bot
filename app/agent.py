"""The agent loop: stream one model turn, run the tools it asks for, repeat.

The agent has read-only tools. Nothing it can call changes stock, price or discount.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from typing import Iterator

from sqlalchemy import select
from sqlalchemy.orm import Session

from . import catalog
from .config import HISTORY_LIMIT, MAX_TOKENS, MODEL, ROOT, settings
from .db import Message, Usage

MAX_TOOL_ROUNDS = 4
# USD per million tokens for MODEL (architecture.md section 4).
PRICE_INPUT, PRICE_OUTPUT = 0.10, 0.50

TOOLS = [
    {
        "name": "search_products",
        "description": "Search the store's catalog by free text (name or use), by category id, or for discounted products. Returns ids, prices after discount and availability.",
        "input_schema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "product name or a word about its use, in Hebrew or English"},
                "category": {"type": "string", "description": "category id from the list in the instructions"},
                "on_sale": {"type": "boolean", "description": "only products that are discounted now"},
            },
            "additionalProperties": False,
        },
    },
    {
        "name": "get_product",
        "description": "Full details of one product: stock, use, price after discount, kosher certificate, minimum age.",
        "input_schema": {
            "type": "object",
            "properties": {"product_id": {"type": "integer"}},
            "required": ["product_id"],
            "additionalProperties": False,
        },
    },
]

FALLBACK = {
    "refusal": {"he": "בזה אני לא יכול לעזור. אפשר לשאול על המוצרים בחנות.", "en": "I can't help with that. You can ask about the store's products."},
    "error": {"he": "משהו השתבש. נסו שוב בעוד דקה.", "en": "Something went wrong. Please try again in a minute."},
}


@dataclass
class Turn:
    """The final state of one model call."""

    stop_reason: str = "end_turn"
    content: list[dict] = field(default_factory=list)
    input_tokens: int = 0
    output_tokens: int = 0


class FakeModel:
    """No network. Tests push scripted turns: (text, Turn)."""

    def __init__(self):
        self.turns: list[tuple[str, Turn]] = []
        self.calls: list[list[dict]] = []

    def stream(self, system: str, messages: list[dict]) -> Iterator[str | Turn]:
        self.calls.append(list(messages))
        text, turn = self.turns.pop(0) if self.turns else ("(מודל מדומה)", Turn(input_tokens=10, output_tokens=5))
        if text:
            yield text
        yield turn


class ClaudeModel:
    def __init__(self):
        import anthropic

        self.client = anthropic.Anthropic(api_key=settings.api_key, max_retries=3, timeout=60)

    def stream(self, system: str, messages: list[dict]) -> Iterator[str | Turn]:
        with self.client.messages.stream(
            model=MODEL, max_tokens=MAX_TOKENS, system=system, messages=messages, tools=TOOLS,
            # Short catalog answers: no thinking, so the whole token budget is the reply.
            thinking={"type": "disabled"}, output_config={"effort": "low"},
        ) as stream:
            yield from stream.text_stream
            final = stream.get_final_message()
        usage = final.usage
        yield Turn(final.stop_reason or "end_turn",
                   [b.model_dump(mode="json", exclude_none=True, include={"type", "text", "id", "name", "input"}) for b in final.content],
                   usage.input_tokens, usage.output_tokens)


def get_model():
    return FakeModel() if settings.model_provider == "fake" else ClaudeModel()


LANGUAGE_NAMES = {"he": "עברית", "en": "אנגלית (English)"}
# Sent next to the question (never saved): the system prompt alone did not beat older answers.
LANGUAGE_NOTES = {"he": "(הנחיית המערכת: ענה בעברית בלבד, בלי מילים באנגלית בסוגריים.)",
                  "en": "(System note: answer in English only.)"}


def reply_language(text: str, ui_lang: str) -> str:
    """The language of the question decides; the page's language only when it has no letters."""
    if re.search("[\u05d0-\u05ea]", text):
        return "he"
    return "en" if re.search("[A-Za-z]", text) else ui_lang


def localize(data, lang: str):
    """Keep one language in what a tool returns, so the model cannot answer in both."""
    if isinstance(data, list):
        return [localize(item, lang) for item in data]
    if not isinstance(data, dict):
        return data
    return {key: localize(data.get(f"{key}_en", value) if lang == "en" else value, lang)
            for key, value in data.items() if not key.endswith("_en")}


def system_prompt(db: Session, lang: str) -> str:
    name = "name_en" if lang == "en" else "name"
    lines = "\n".join(f"- {c['id']}: {c[name]}" for c in catalog.categories(db))
    text = (ROOT / "app" / "prompts" / "system.md").read_text(encoding="utf-8")
    return text.replace("{{CATEGORIES}}", lines).replace("{{LANGUAGE}}", LANGUAGE_NAMES[lang])


def history(db: Session, session: str) -> list[dict]:
    rows = db.scalars(select(Message).where(Message.session == session).order_by(Message.id.desc())
                      .limit(HISTORY_LIMIT)).all()
    messages = [{"role": m.role, "content": m.text} for m in reversed(rows)]
    while messages and messages[0]["role"] != "user":
        messages.pop(0)
    return messages


def run_tool(db: Session, name: str, args: dict, lang: str) -> str:
    try:
        if name == "search_products":
            result = catalog.search_products(db, str(args.get("query", "")), str(args.get("category", "")),
                                             bool(args.get("on_sale", False)))
        elif name == "get_product":
            result = catalog.get_product(db, int(args["product_id"]))
        else:
            result = {"error": "unknown tool"}
    except (KeyError, TypeError, ValueError) as exc:  # the model sees the error and can retry
        result = {"error": type(exc).__name__}
    return json.dumps(localize(result, lang), ensure_ascii=False)


def run_turn(db: Session, session: str, text: str, lang: str, model) -> Iterator[dict]:
    """Events for the page: {"type": "text"|"tool"|"done"}. The exchange is saved at the end."""
    question = {"role": "user", "content": [{"type": "text", "text": text}, {"type": "text", "text": LANGUAGE_NOTES[lang]}]}
    messages = history(db, session) + [question]
    db.add(Message(session=session, role="user", text=text))
    db.commit()
    pieces: list[str] = []
    try:
        system = system_prompt(db, lang)
        for round_no in range(MAX_TOOL_ROUNDS + 1):
            turn, said = None, []
            for item in model.stream(system, messages):
                if isinstance(item, Turn):
                    turn = item
                else:
                    said.append(item)
            db.add(Usage(input_tokens=turn.input_tokens, output_tokens=turn.output_tokens,
                         cost_usd=(turn.input_tokens * PRICE_INPUT + turn.output_tokens * PRICE_OUTPUT) / 1_000_000))
            db.commit()
            uses = [b for b in turn.content if b.get("type") == "tool_use"]
            if turn.stop_reason != "tool_use" or not uses or round_no == MAX_TOOL_ROUNDS:
                # Only the final answer is shown: text written before a tool call ("I'll check...") is dropped.
                if answer := "".join(said):
                    pieces.append(answer)
                    yield {"type": "text", "text": answer}
                break
            results = []
            for use in uses:
                yield {"type": "tool", "name": use["name"]}
                results.append({"type": "tool_result", "tool_use_id": use["id"], "content": run_tool(db, use["name"], use.get("input") or {}, lang)})
            messages += [{"role": "assistant", "content": turn.content}, {"role": "user", "content": results}]
        if not "".join(pieces).strip():
            key = "refusal" if turn.stop_reason == "refusal" else "error"
            pieces.append(FALLBACK[key][lang])
            yield {"type": "text", "text": FALLBACK[key][lang]}
    except Exception as exc:  # noqa: BLE001 - the customer gets a sentence, the log gets the reason
        print(f"chat error: {type(exc).__name__}: {exc}", flush=True)
        db.rollback()
        pieces.append(FALLBACK["error"][lang])
        yield {"type": "text", "text": FALLBACK["error"][lang]}
    db.add(Message(session=session, role="assistant", text="".join(pieces).strip()))
    db.commit()
    yield {"type": "done"}
