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
        ("нужны саморезы дерево 4.2*75 упаковка 1000", "SAM-0023"),
        ("саморез дерево 4,2 x 75 200 шт", "SAM-0022"),
        ("кабель ввгнг ls 3 x 1.5", "KAB-0010"),
        ("дай бур сдс плюс 10 на 210", "BIT-0080"),
        ("бита филипс ph2 длина 50", "BIT-0005"),
        ("диск для резки металла 125 1.2", "DSK-0004"),
        ("перчатки нитрил", "PER-0002"),
        ("изолента черная нужна", "RAS-0002"),
        ("болт десятка 30 мм", "KRP-0009"),
        ("гайка на десять", "KRP-0020"),
        ("профильная труба 20 20 2", "TRB-0003"),
    ],
)
def test_unseen_specific_messages_are_matched(matcher: ProductMatcher, message: str, sku: str) -> None:
    result = matcher.match(message)

    assert result.status == "matched"
    assert result.candidates[0].sku == sku


@pytest.mark.parametrize(
    ("message", "sku"),
    [
        ("самарезы по дереву 3.5х45 пачка 200", "SAM-0010"),
        ("саморзы по дереву 3.5х45 пачка 200", "SAM-0010"),
        ("бта ph2 50 мм", "BIT-0005"),
        ("перчаткт нитриловые есть?", "PER-0002"),
    ],
)
def test_unseen_product_word_typos_are_matched(matcher: ProductMatcher, message: str, sku: str) -> None:
    result = matcher.match(message)

    assert result.status == "matched"
    assert result.candidates[0].sku == sku


@pytest.mark.parametrize(
    ("message", "expected_sku"),
    [
        ("диск отрезной", "DSK-0001"),
        ("круг зачистной сто двадцать пять", "DSK-0018"),
        ("кабель силовой ввгнг", "KAB-0001"),
        ("саморез гкл 35", "SAM-0064"),
        ("ушм 125 мм", "INS-0006"),
        ("перфоратор sds плюс", "INS-0005"),
        ("круг на липучке 125", "RAS-0054"),
    ],
)
def test_unseen_incomplete_messages_are_ambiguous(
    matcher: ProductMatcher, message: str, expected_sku: str
) -> None:
    result = matcher.match(message)

    assert result.status == "ambiguous"
    assert 2 <= len(result.candidates) <= 3
    assert expected_sku in {candidate.sku for candidate in result.candidates}


@pytest.mark.parametrize(
    "message",
    [
        "у вас доставка завтра?",
        "мой заказ 125 где",
        "можно счет на оплату",
        "адрес склада напишите",
        "оплата картой доступна",
        "спасибо за заказ",
        "нужен 125",
        "сколько стоит доставка",
        "битва",
        "битва 2",
        "битва 50 мм",
        "битва за заказ 2",
        "битва нитриловые",
    ],
)
def test_unseen_non_product_messages_are_not_found(matcher: ProductMatcher, message: str) -> None:
    result = matcher.match(message)

    assert result.status == "not_found"
    assert result.candidates == []


def test_runtime_code_does_not_read_messages_txt() -> None:
    app_sources = "\n".join(path.read_text(encoding="utf-8") for path in Path("app").glob("*.py"))

    assert "messages.txt" not in app_sources


def test_runtime_code_does_not_hardcode_catalog_skus() -> None:
    app_sources = "\n".join(path.read_text(encoding="utf-8") for path in Path("app").glob("*.py"))

    assert "SAM-" not in app_sources
    assert "KAB-" not in app_sources
    assert "DSK-" not in app_sources
    assert "INS-" not in app_sources
    assert "BIT-" not in app_sources
    assert "KRP-" not in app_sources
    assert "RAS-" not in app_sources
