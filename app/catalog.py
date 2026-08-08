from __future__ import annotations

import csv
from dataclasses import dataclass
from pathlib import Path

from app.normalization import NormalizedText, normalize_text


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
        for row in reader:
            products.append(
                Product(
                    sku=row["sku"],
                    name=row["name"],
                    unit=row["unit"],
                    price=float(row["price"]),
                    normalized=normalize_text(row["name"]),
                )
            )
    return products
