from __future__ import annotations

from dataclasses import dataclass
from difflib import SequenceMatcher
from typing import Literal

try:
    from rapidfuzz import fuzz
except ImportError:  # pragma: no cover - useful when running without optional deps.
    fuzz = None

from app.catalog import Product
from app.normalization import NormalizedText, normalize_text


MatchStatus = Literal["matched", "ambiguous", "not_found"]


@dataclass(frozen=True)
class Candidate:
    sku: str
    confidence: float


@dataclass(frozen=True)
class MatchResult:
    message: str
    status: MatchStatus
    candidates: list[Candidate]


class ProductMatcher:
    def __init__(self, products: list[Product]) -> None:
        self.products = products

    def match(self, message: str) -> MatchResult:
        query = normalize_text(message)
        if query.is_non_product_like or not query.is_product_like:
            return MatchResult(message=message, status="not_found", candidates=[])

        scored = sorted(
            (
                (self._score(query, product), product)
                for product in self.products
            ),
            key=lambda item: item[0],
            reverse=True,
        )

        filtered = [(score, product) for score, product in scored if score >= 0.42]
        if query.dimensions:
            filtered = [
                (score, product)
                for score, product in filtered
                if not self._is_missing_required_dimension(query, product.normalized)
            ]
        filtered = filtered[:3]
        if not filtered:
            return MatchResult(message=message, status="not_found", candidates=[])

        top_score, top_product = filtered[0]
        second_score = filtered[1][0] if len(filtered) > 1 else 0.0
        candidates = [
            Candidate(sku=product.sku, confidence=round(score, 2))
            for score, product in filtered
        ]

        if self._is_missing_required_dimension(query, top_product.normalized):
            return MatchResult(message=message, status="not_found", candidates=[])

        matched_threshold = 0.64 if len(filtered) == 1 else 0.68
        if (
            self._is_specific_enough(query)
            and top_score >= matched_threshold
            and (len(filtered) == 1 or top_score - second_score >= 0.08)
        ):
            return MatchResult(message=message, status="matched", candidates=[candidates[0]])

        if len(candidates) < 2:
            return MatchResult(message=message, status="not_found", candidates=[])

        return MatchResult(message=message, status="ambiguous", candidates=candidates)

    def _score(self, query: NormalizedText, product: Product) -> float:
        product_normalized = product.normalized
        text_score = _text_similarity(query.text, product_normalized.text) * 0.38
        token_score = _token_overlap(query.tokens, product_normalized.tokens) * 0.22
        category_score = _set_score(query.categories, product_normalized.categories) * 0.18
        dimension_score = _dimension_score(query.dimensions, product_normalized.dimensions) * 0.16
        attribute_score = _set_score(query.attributes, product_normalized.attributes) * 0.08
        material_score = _material_score(query.materials, product_normalized.materials) * 0.04
        pack_score = _pack_score(query.pack_size, product_normalized.pack_size) * 0.02
        unit_score = _unit_score(query.unit_hint, product.unit) * 0.04

        score = (
            text_score
            + token_score
            + category_score
            + dimension_score
            + attribute_score
            + material_score
            + pack_score
            + unit_score
        )

        if query.categories and product_normalized.categories and query.categories.isdisjoint(product_normalized.categories):
            score -= 0.22
        if query.dimensions and product_normalized.dimensions:
            if not _has_compatible_dimension(query.dimensions, product_normalized.dimensions):
                score -= 0.2
        if query.materials and product_normalized.materials and query.materials.isdisjoint(product_normalized.materials):
            score -= 0.08
        if query.pack_size and product_normalized.pack_size and query.pack_size != product_normalized.pack_size:
            score -= 0.05
        if query.unit_hint and query.unit_hint != product.unit:
            score -= 0.08

        return max(0.0, min(0.99, score))

    @staticmethod
    def _is_specific_enough(query: NormalizedText) -> bool:
        return bool(query.categories and (query.dimensions or query.materials or query.pack_size or len(query.tokens) >= 3))

    @staticmethod
    def _is_missing_required_dimension(query: NormalizedText, product: NormalizedText) -> bool:
        if not query.dimensions:
            return False
        return not all(
            _dimension_is_compatible(query_dimension, product.dimensions)
            for query_dimension in set(query.dimensions)
        )


def _text_similarity(left: str, right: str) -> float:
    if not left or not right:
        return 0.0
    if fuzz is not None:
        return fuzz.token_set_ratio(left, right) / 100
    return SequenceMatcher(None, left, right).ratio()


def _token_overlap(query_tokens: tuple[str, ...], product_tokens: tuple[str, ...]) -> float:
    query = {token for token in query_tokens if len(token) > 1}
    product = {token for token in product_tokens if len(token) > 1}
    if not query or not product:
        return 0.0
    return len(query & product) / len(query)


def _set_score(query_values: frozenset[str], product_values: frozenset[str]) -> float:
    if not query_values or not product_values:
        return 0.0
    return len(query_values & product_values) / len(query_values)


def _dimension_score(query_dimensions: tuple[str, ...], product_dimensions: tuple[str, ...]) -> float:
    if not query_dimensions:
        return 0.0
    product = set(product_dimensions)
    if not product:
        return 0.0
    compatible = sum(
        1
        for query_dimension in set(query_dimensions)
        if _dimension_is_compatible(query_dimension, product_dimensions)
    )
    return compatible / len(set(query_dimensions))


def _has_compatible_dimension(query_dimensions: tuple[str, ...], product_dimensions: tuple[str, ...]) -> bool:
    return any(_dimension_is_compatible(dimension, product_dimensions) for dimension in query_dimensions)


def _dimension_is_compatible(query_dimension: str, product_dimensions: tuple[str, ...]) -> bool:
    product = set(product_dimensions)
    if query_dimension in product:
        return True
    if " " in query_dimension and query_dimension.split()[0] in product:
        return True
    if "х" not in query_dimension:
        return False
    parts = query_dimension.split("х")
    if query_dimension in product:
        return True
    if len(set(parts)) != len(parts):
        return False
    return all(part in product for part in parts)


def _material_score(query_materials: frozenset[str], product_materials: frozenset[str]) -> float:
    if not query_materials:
        return 0.0
    if not product_materials:
        return 0.0
    return len(query_materials & product_materials) / len(query_materials)


def _pack_score(query_pack: int | None, product_pack: int | None) -> float:
    if query_pack is None:
        return 0.0
    return 1.0 if query_pack == product_pack else 0.0


def _unit_score(query_unit: str | None, product_unit: str) -> float:
    if query_unit is None:
        return 0.0
    return 1.0 if query_unit == product_unit else 0.0
