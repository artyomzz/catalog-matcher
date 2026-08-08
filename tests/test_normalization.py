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


@pytest.mark.parametrize(
    ("message", "expected_token"),
    [
        ("самарезы по дереву 3.5х45 пачка 200", "саморез"),
        ("бта ph2 50 мм", "бита"),
        ("перчаткт нитриловые есть?", "перчатки"),
    ],
)
def test_corrects_typos_in_product_words(message: str, expected_token: str) -> None:
    normalized = normalize_text(message)

    assert expected_token in normalized.tokens
    assert normalized.is_product_like


@pytest.mark.parametrize("message", ["битва", "битва за заказ", "битва 2", "битва 50 мм", "битва нитриловые"])
def test_does_not_correct_non_product_words_without_product_context(message: str) -> None:
    normalized = normalize_text(message)

    assert normalized.fuzzy_categories == frozenset({"bit"}) or normalized.fuzzy_categories == frozenset()
    assert not normalized.is_product_like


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
    assert "750 вт" in normalized.dimensions
    assert "750" in normalized.dimensions


def test_normalizes_compact_voltage_unit() -> None:
    normalized = normalize_text("шурик на 12в недорогой")

    assert "12 в" in normalized.dimensions
    assert "12" in normalized.dimensions
    assert "12в" not in normalized.dimensions
    assert "шуруповерт" in normalized.tokens


@pytest.mark.parametrize("message", ["заказ 125", "доставка 125", "сколько стоит 125", "12 в", "4512"])
def test_plain_numbers_do_not_make_message_product_like(message: str) -> None:
    normalized = normalize_text(message)

    assert not normalized.is_product_like


def test_extracts_disc_attributes() -> None:
    normalized = normalize_text("круг зачистной на 125")

    assert normalized.attributes == frozenset({"cleaning"})
    assert normalized.form_factors == frozenset({"wheel"})


def test_extracts_cable_variant_attribute() -> None:
    normalized = normalize_text("ввгнг ls 3 x 1.5")

    assert normalized.categories == frozenset({"cable"})
    assert "ls" in normalized.attributes
    assert "3х1.5" in normalized.dimensions


def test_extracts_disc_material_attribute_and_compound_dimension() -> None:
    normalized = normalize_text("диск для резки металла 125 1.2")

    assert normalized.categories == frozenset({"disc"})
    assert "cutting" in normalized.attributes
    assert "металл" in normalized.materials
    assert "125х1.2" in normalized.dimensions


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
