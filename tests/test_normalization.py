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
