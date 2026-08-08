from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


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
