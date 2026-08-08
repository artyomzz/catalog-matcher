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
    result = matcher.match("изолента синяя")

    assert result.status == "not_found"
    assert result.candidates == []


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
