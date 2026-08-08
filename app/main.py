from __future__ import annotations

from pathlib import Path
from typing import Literal

from fastapi import FastAPI
from pydantic import BaseModel, Field

from app.catalog import load_catalog
from app.matcher import ProductMatcher


ROOT_DIR = Path(__file__).resolve().parent.parent
CATALOG_PATH = ROOT_DIR / "catalog_excel.csv"
Status = Literal["matched", "ambiguous", "not_found"]


class MatchRequest(BaseModel):
    messages: list[str] = Field(..., max_length=500)


class CandidateResponse(BaseModel):
    sku: str
    confidence: float


class MatchItemResponse(BaseModel):
    message: str
    status: Status
    candidates: list[CandidateResponse]


class MatchResponse(BaseModel):
    results: list[MatchItemResponse]


app = FastAPI(title="Catalog Matcher")
matcher = ProductMatcher(load_catalog(CATALOG_PATH))


@app.post("/match", response_model=MatchResponse)
async def match_products(request: MatchRequest) -> MatchResponse:
    results = []
    for message in request.messages:
        result = matcher.match(message)
        results.append(
            MatchItemResponse(
                message=result.message,
                status=result.status,
                candidates=[
                    CandidateResponse(sku=candidate.sku, confidence=candidate.confidence)
                    for candidate in result.candidates
                ],
            )
        )
    return MatchResponse(results=results)
