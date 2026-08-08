from __future__ import annotations

import csv
from dataclasses import dataclass
from pathlib import Path

from app.normalization import NormalizedText, normalize_text


REQUIRED_COLUMNS = {"sku", "name", "unit", "price"}


@dataclass(frozen=True)
class Product:
    sku: str
    name: str
    unit: str
    price: float
    normalized: NormalizedText


def load_catalog(path: Path) -> list[Product]:
    products: list[Product] = []
    with path.open(encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)
        missing_columns = REQUIRED_COLUMNS - set(reader.fieldnames or [])
        if missing_columns:
            columns = ", ".join(sorted(missing_columns))
            raise ValueError(f"Catalog {path} is missing required columns: {columns}")

        for line_number, row in enumerate(reader, start=2):
            try:
                price = float(row["price"])
            except (TypeError, ValueError) as error:
                raise ValueError(f"Catalog {path} has invalid price at line {line_number}: {row['price']}") from error

            products.append(
                Product(
                    sku=row["sku"],
                    name=row["name"],
                    unit=row["unit"],
                    price=price,
                    normalized=normalize_text(row["name"]),
                )
            )
    return products
