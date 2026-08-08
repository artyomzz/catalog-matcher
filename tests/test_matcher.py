from pathlib import Path

import pytest

from app.catalog import load_catalog
from app.matcher import ProductMatcher


@pytest.fixture(scope="module")
def matcher() -> ProductMatcher:
    return ProductMatcher(load_catalog(Path("catalog_excel.csv")))


@pytest.mark.parametrize(
    ("message", "sku"),
    [
        ("кабель шввп 2х0.5 сколько за метр", "KAB-0017"),
        ("диск пильный 190 на 48 зубьев", "DSK-0034"),
        ("уровень 1000 мм есть?", "RIN-0024"),
        ("гайки м10 нужны", "KRP-0020"),
        ("лента фум 12 мм", "RAS-0060"),
        ("гкл 9.5 сколько лист", "GKL-0001"),
        ("хомуты пластиковые 4.8х400", "RAS-0014"),
        ("сдс бур 6 на 110", "BIT-0074"),
        ("саморезы по дереву 3.5х45 пачка 200", "SAM-0010"),
        ("труба профильная 20х20х2", "TRB-0003"),
        ("ввгнг лс 3х1.5", "KAB-0010"),
        ("диск отрезной по металлу 115х1.2", "DSK-0002"),
        ("бур sds 10х210", "BIT-0080"),
        ("дюбель-гвоздь 6х60", "KRP-0048"),
        ("болт м10х30", "KRP-0009"),
        ("шпилька м10 метровая", "KRP-0034"),
        ("рулетка 5м", "RAS-0025"),
    ],
)
def test_specific_catalog_messages_are_matched(matcher: ProductMatcher, message: str, sku: str) -> None:
    result = matcher.match(message)

    assert result.status == "matched"
    assert result.candidates[0].sku == sku


@pytest.mark.parametrize(
    "message",
    [
        "нужен кабель",
        "дайте дюбелей",
        "сверло нужно",
        "какие есть диски",
        "перфоратор посоветуйте",
        "шуруповерт как у макиты, только дешевле",
        "саморезы гкл 3.5х25",
    ],
)
def test_incomplete_product_messages_are_ambiguous(matcher: ProductMatcher, message: str) -> None:
    result = matcher.match(message)

    assert result.status == "ambiguous"
    assert 2 <= len(result.candidates) <= 3


def test_single_weak_candidate_is_not_reported_as_ambiguous(matcher: ProductMatcher) -> None:
    result = matcher.match("изолента фиолетовая")

    assert result.status == "not_found"
    assert result.candidates == []


def test_pack_hint_prioritizes_packaged_screws_over_weight_unit(matcher: ProductMatcher) -> None:
    result = matcher.match("саморезы по дереву 4.2 на 75, пачку")

    assert result.status == "ambiguous"
    assert result.candidates[0].sku in {"SAM-0022", "SAM-0023"}
    assert all(candidate.sku != "SAM-0024" for candidate in result.candidates[:2])


@pytest.mark.parametrize(
    ("message", "sku"),
    [
        ("саморезы по дереву 4.2х75 пачка 200", "SAM-0022"),
        ("саморезы по дереву 4.2х75 пачка 1000", "SAM-0023"),
        ("саморезы по дереву 4.2х75 кг", "SAM-0024"),
    ],
)
def test_exact_unit_and_pack_size_are_matched(matcher: ProductMatcher, message: str, sku: str) -> None:
    result = matcher.match(message)

    assert result.status == "matched"
    assert len(result.candidates) == 1
    assert result.candidates[0].sku == sku


def test_partial_metric_thread_returns_candidates_without_confident_match(matcher: ProductMatcher) -> None:
    result = matcher.match("болт м10")

    assert result.status == "ambiguous"
    assert 2 <= len(result.candidates) <= 3
    assert {candidate.sku for candidate in result.candidates}.issubset(
        {"KRP-0009", "KRP-0010", "KRP-0011", "KRP-0012", "KRP-0013"}
    )


@pytest.mark.parametrize(
    ("message", "expected_skus"),
    [
        ("лобзик 580", {"INS-0029", "INS-0031"}),
        ("фен 2000", {"INS-0030", "INS-0032"}),
    ],
)
def test_catalog_categories_with_brand_variants_are_ambiguous(
    matcher: ProductMatcher, message: str, expected_skus: set[str]
) -> None:
    result = matcher.match(message)

    assert result.status == "ambiguous"
    assert {candidate.sku for candidate in result.candidates} == expected_skus


def test_compact_voltage_screwdriver_query_returns_ambiguous_12v_candidates(matcher: ProductMatcher) -> None:
    result = matcher.match("шурик на 12в недорогой")

    assert result.status == "ambiguous"
    assert 2 <= len(result.candidates) <= 3
    assert {candidate.sku for candidate in result.candidates}.issubset(
        {"INS-0003", "INS-0010", "INS-0017", "INS-0024"}
    )


@pytest.mark.parametrize("message", ["дрель 750вт", "лобзик 580вт", "фен 2000вт", "шуруповерт 18в"])
def test_compact_power_and_voltage_units_are_not_lost(matcher: ProductMatcher, message: str) -> None:
    result = matcher.match(message)

    assert result.status != "not_found"
    assert result.candidates


@pytest.mark.parametrize("message", ["заказ 125", "доставка 125", "сколько стоит 125", "12 в", "4512"])
def test_plain_numeric_non_product_messages_are_not_found(matcher: ProductMatcher, message: str) -> None:
    result = matcher.match(message)

    assert result.status == "not_found"
    assert result.candidates == []


def test_cleaning_disc_query_keeps_cleaning_disc_in_top_candidates(matcher: ProductMatcher) -> None:
    result = matcher.match("круг зачистной на 125")

    assert result.status == "ambiguous"
    skus = [candidate.sku for candidate in result.candidates]
    assert "DSK-0018" in skus
    assert skus.index("DSK-0018") < 3


@pytest.mark.parametrize(
    "message",
    [
        "здравствуйте, вы до скольки работаете?",
        "можно оплатить картой при получении?",
        "где находится ваш магазин",
        "статус заказа 4512 подскажите",
        "спасибо, заказ получил, все отлично",
    ],
)
def test_non_product_messages_are_not_found(matcher: ProductMatcher, message: str) -> None:
    result = matcher.match(message)

    assert result.status == "not_found"
    assert result.candidates == []


@pytest.mark.parametrize(
    "message",
    [
        "саморезы по металлу 4.2х70",
        "труба профильная 35х35",
        "кабель ввгнг 4х2.5",
        "ушм на 150",
        "бита t50",
        "шпилька м16 метровая",
    ],
)
def test_missing_sizes_are_not_confidently_matched(matcher: ProductMatcher, message: str) -> None:
    result = matcher.match(message)

    assert result.status != "matched"


@pytest.mark.parametrize(
    "message",
    [
        "саморезы по металлу 4.2х70",
        "труба профильная 35х35",
        "кабель ввгнг 4х2.5",
        "ушм на 150",
        "бита t50",
        "шпилька м16 метровая",
    ],
)
def test_missing_sizes_are_not_found(matcher: ProductMatcher, message: str) -> None:
    result = matcher.match(message)

    assert result.status == "not_found"
    assert result.candidates == []
