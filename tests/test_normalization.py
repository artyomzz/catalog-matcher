import pytest

from app.normalization import normalize_text


def test_extracts_dimension_written_with_na() -> None:
    normalized = normalize_text("саморезы по дереву 4.2 на 75, пачку")

    assert "4.2х75" in normalized.dimensions
    assert "саморез" in normalized.tokens


def test_normalizes_common_synonyms() -> None:
    normalized = normalize_text("сдс бур, шурик, болгарка, гкл, ввгнг лс")

    assert "sds" in normalized.tokens
    assert "шуруповерт" in normalized.tokens
    assert "ушм" in normalized.tokens
    assert "гипсокартон" in normalized.tokens
    assert "ввгнг" in normalized.tokens
    assert "ls" in normalized.tokens


def test_cyrillic_grit_letter_is_normalized() -> None:
    normalized = normalize_text("наждачка р120 листами")

    assert "p120" in normalized.dimensions


def test_extracts_metric_thread_from_compound_size() -> None:
    normalized = normalize_text("болт м10х30")

    assert "м10х30" in normalized.dimensions
    assert "м10" in normalized.dimensions


def test_extracts_compact_length_and_power_units() -> None:
    normalized = normalize_text("рулетка 5м и дрель 750вт")

    assert "5м" in normalized.dimensions
    assert "750" in normalized.dimensions


def test_extracts_unit_hint_from_pack_word() -> None:
    normalized = normalize_text("саморезы по дереву 4.2х75 пачку")

    assert normalized.unit_hint == "уп"


@pytest.mark.parametrize(
    ("message", "unit_hint"),
    [
        ("саморезы по дереву 4.2х75 кг", "кг"),
        ("гкл 9.5 сколько лист", "лист"),
        ("кабель шввп 2х0.5 сколько за метр", "м"),
        ("перчатки нитриловые пару", "пара"),
    ],
)
def test_extracts_common_unit_hints(message: str, unit_hint: str) -> None:
    normalized = normalize_text(message)

    assert normalized.unit_hint == unit_hint
