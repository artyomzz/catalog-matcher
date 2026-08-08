from __future__ import annotations

import re
from dataclasses import dataclass
from difflib import SequenceMatcher
from typing import Callable, Literal

try:
    from rapidfuzz import fuzz
except ImportError:  # pragma: no cover - запасной путь для запуска без optional dependency.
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


@dataclass(frozen=True)
class FeatureRule:
    # Правило описывает целую группу признаков, чтобы не зашивать доменные слова в scoring.
    name: str
    weight: float
    missing_penalty: float
    mismatch_penalty: float
    query_values: Callable[[NormalizedText], frozenset[str] | tuple[str, ...]]
    product_values: Callable[[Product], frozenset[str] | tuple[str, ...]]
    scorer: Callable[[frozenset[str] | tuple[str, ...], frozenset[str] | tuple[str, ...]], float]


class ProductMatcher:
    def __init__(self, products: list[Product]) -> None:
        self.products = products

    def match(self, message: str) -> MatchResult:
        query = normalize_text(message)
        if query.is_non_product_like or not query.is_product_like:
            return MatchResult(message=message, status="not_found", candidates=[])

        # Сначала ранжируем весь каталог, а потом включаем защитные фильтры против ложных совпадений.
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
            # Размер из запроса считаем жестким ограничением: лучше not_found, чем соседний размер.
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

        matched_threshold = _matched_threshold(query, len(filtered))
        if (
            self._is_specific_enough(query)
            and top_score >= matched_threshold
            and (len(filtered) == 1 or top_score - second_score >= 0.08)
            and not _has_confidence_blocker(query, top_product)
        ):
            return MatchResult(message=message, status="matched", candidates=[candidates[0]])

        if len(candidates) < 2:
            return MatchResult(message=message, status="not_found", candidates=[])

        return MatchResult(message=message, status="ambiguous", candidates=candidates)

    def _score(self, query: NormalizedText, product: Product) -> float:
        product_normalized = product.normalized
        product_text = _product_text_for_similarity(query, product_normalized)
        text_score = _text_similarity(query.text, product_text) * 0.38
        token_score = _token_overlap(query.tokens, product_normalized.tokens) * 0.22
        pack_score = _pack_score(query.pack_size, product_normalized.pack_size) * 0.02
        unit_score = _unit_score(query.unit_hint, product.unit) * 0.04

        score = text_score + token_score + pack_score + unit_score
        # Все предметные признаки проходят через единую таблицу весов и штрафов.
        for rule in FEATURE_RULES:
            query_values = rule.query_values(query)
            product_values = rule.product_values(product)
            score += rule.scorer(query_values, product_values) * rule.weight
            score -= _feature_penalty(query_values, product_values, rule)

        if query.pack_size is not None and product_normalized.pack_size is not None and query.pack_size != product_normalized.pack_size:
            score -= 0.05
        if query.unit_hint and query.unit_hint != product.unit:
            score -= 0.08

        return max(0.0, min(0.99, score))

    @staticmethod
    def _is_specific_enough(query: NormalizedText) -> bool:
        return bool(
            query.categories
            and (query.dimensions or query.attributes or query.materials or query.pack_size or len(query.tokens) >= 3)
        )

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


def _matched_threshold(query: NormalizedText, candidate_count: int) -> float:
    threshold = 0.64 if candidate_count == 1 else 0.68
    # Короткий запрос может быть точным без размера, если в нем есть сильный материал/атрибут.
    if not query.dimensions and (query.attributes or query.materials):
        threshold -= 0.05
    return threshold


def _product_text_for_similarity(query: NormalizedText, product: NormalizedText) -> str:
    if query.dimensions:
        return product.text
    # Без размера в запросе не даем размерам из каталога перетягивать текстовую похожесть.
    tokens = [
        token
        for token in product.tokens
        if token not in product.dimensions and not any(char.isdigit() for char in token)
    ]
    return " ".join(tokens)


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


def _feature_penalty(
    query_values: frozenset[str] | tuple[str, ...],
    product_values: frozenset[str] | tuple[str, ...],
    rule: FeatureRule,
) -> float:
    # Отсутствующие и конфликтующие явные признаки штрафуются одинаково для всех групп.
    if not query_values:
        return 0.0
    if not product_values:
        return rule.missing_penalty
    if rule.scorer(query_values, product_values) > 0:
        return 0.0
    return rule.mismatch_penalty


def _has_confidence_blocker(query: NormalizedText, product: Product) -> bool:
    # Конфликт явного признака допустим в candidates, но не должен становиться matched.
    normalized = product.normalized
    return (
        _has_feature_mismatch(query.attributes, normalized.attributes)
        or _has_feature_mismatch(query.form_factors, normalized.form_factors)
        or _has_feature_mismatch(query.materials, normalized.materials)
    )


def _has_feature_mismatch(query_values: frozenset[str], product_values: frozenset[str]) -> bool:
    return bool(query_values and product_values and query_values.isdisjoint(product_values))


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
    # Разговорное "десятка" после нормализации дает "10"; для резьбы это совместимо с "м10".
    if re.fullmatch(r"\d+(?:\.\d+)?", query_dimension) and f"м{query_dimension}" in product:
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


def _pack_score(query_pack: int | None, product_pack: int | None) -> float:
    if query_pack is None:
        return 0.0
    return 1.0 if query_pack == product_pack else 0.0


def _unit_score(query_unit: str | None, product_unit: str) -> float:
    if query_unit is None:
        return 0.0
    return 1.0 if query_unit == product_unit else 0.0


FEATURE_RULES = (
    # Веса консервативные: совпадения помогают, но конфликты явных признаков вредят сильнее.
    FeatureRule(
        name="category",
        weight=0.18,
        missing_penalty=0.0,
        mismatch_penalty=0.22,
        query_values=lambda text: text.categories,
        product_values=lambda product: product.normalized.categories,
        scorer=_set_score,
    ),
    FeatureRule(
        name="dimension",
        weight=0.16,
        missing_penalty=0.0,
        mismatch_penalty=0.2,
        query_values=lambda text: text.dimensions,
        product_values=lambda product: product.normalized.dimensions,
        scorer=_dimension_score,
    ),
    FeatureRule(
        name="attribute",
        weight=0.12,
        missing_penalty=0.12,
        mismatch_penalty=0.16,
        query_values=lambda text: text.attributes,
        product_values=lambda product: product.normalized.attributes,
        scorer=_set_score,
    ),
    FeatureRule(
        name="form_factor",
        weight=0.04,
        missing_penalty=0.02,
        mismatch_penalty=0.06,
        query_values=lambda text: text.form_factors,
        product_values=lambda product: product.normalized.form_factors,
        scorer=_set_score,
    ),
    FeatureRule(
        name="material",
        weight=0.08,
        missing_penalty=0.08,
        mismatch_penalty=0.08,
        query_values=lambda text: text.materials,
        product_values=lambda product: product.normalized.materials,
        scorer=_set_score,
    ),
)
