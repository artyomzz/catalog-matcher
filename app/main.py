from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI

from app.catalog import load_catalog
from app.matcher import ProductMatcher
from app.schemas import MatchRequest, MatchResponse
from app.service import match_messages


ROOT_DIR = Path(__file__).resolve().parent.parent
CATALOG_PATH = ROOT_DIR / "catalog_excel.csv"


app = FastAPI(title="Catalog Matcher")
matcher = ProductMatcher(load_catalog(CATALOG_PATH))


@app.post("/match", response_model=MatchResponse)
def match_products(request: MatchRequest) -> MatchResponse:
    return match_messages(request.messages, matcher)
