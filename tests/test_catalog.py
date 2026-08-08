import pytest

from app.catalog import load_catalog


def test_load_catalog_reports_missing_required_columns(tmp_path) -> None:
    catalog_path = tmp_path / "catalog.csv"
    catalog_path.write_text("sku,name,unit\nSKU-1,Товар,шт\n", encoding="utf-8")

    with pytest.raises(ValueError, match="missing required columns: price"):
        load_catalog(catalog_path)


def test_load_catalog_reports_invalid_price(tmp_path) -> None:
    catalog_path = tmp_path / "catalog.csv"
    catalog_path.write_text("sku,name,unit,price\nSKU-1,Товар,шт,not-a-price\n", encoding="utf-8")

    with pytest.raises(ValueError, match="invalid price at line 2: not-a-price"):
        load_catalog(catalog_path)
