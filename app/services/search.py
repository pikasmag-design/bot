import re
from difflib import SequenceMatcher
from typing import Iterable

from sqlalchemy import Select, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Product, ProductSynonym

ITEM_SPLIT_RE = re.compile(r"[\n,;]+")
QTY_RE = re.compile(r"(?P<qty>\d+)(?:\s?[xх])?")


def normalize_text(text: str) -> str:
    cleaned = re.sub(r"[^\w\s.+-]", " ", text.lower())
    return re.sub(r"\s+", " ", cleaned).strip()


def parse_query(text: str) -> list[dict[str, str | int]]:
    normalized = normalize_text(text)
    raw_items = [chunk.strip() for chunk in ITEM_SPLIT_RE.split(normalized) if chunk.strip()]
    items: list[dict[str, str | int]] = []
    for raw in raw_items:
        qty_match = QTY_RE.search(raw)
        qty = int(qty_match.group("qty")) if qty_match else 1
        cleaned = QTY_RE.sub("", raw).strip()
        items.append({"raw": cleaned or raw, "qty": qty})
    return items


def _score(a: str, b: str) -> float:
    return SequenceMatcher(None, a, b).ratio()


def _build_candidates(query: str, products: Iterable[Product]) -> list[dict[str, str | float]]:
    candidates = []
    for product in products:
        label = f"{product.name_ru} {product.name_lat or ''} {product.sku or ''}".strip()
        score = _score(query, normalize_text(label))
        candidates.append({"product_id": str(product.id), "score": round(score, 2)})
    return sorted(candidates, key=lambda item: item["score"], reverse=True)


async def match_products(session: AsyncSession, items: list[dict[str, str | int]]) -> list[dict[str, object]]:
    results: list[dict[str, object]] = []
    for item in items:
        raw = str(item["raw"])
        normalized = normalize_text(raw)
        stmt: Select = select(Product).where(Product.is_active.is_(True))
        products = (await session.execute(stmt)).scalars().all()
        candidates = _build_candidates(normalized, products)
        synonym_stmt = (
            select(Product)
            .join(ProductSynonym, ProductSynonym.product_id == Product.id)
            .where(ProductSynonym.synonym_text.ilike(f"%{normalized}%"))
        )
        synonyms = (await session.execute(synonym_stmt)).scalars().all()
        if synonyms:
            synonym_candidates = _build_candidates(normalized, synonyms)
            candidates = synonym_candidates + [c for c in candidates if c not in synonym_candidates]
        results.append({"raw": raw, "qty": item["qty"], "candidates": candidates[:3]})
    return results
