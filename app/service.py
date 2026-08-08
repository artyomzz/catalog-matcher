from __future__ import annotations

from app.matcher import ProductMatcher
from app.schemas import CandidateResponse, MatchItemResponse, MatchResponse


def match_messages(messages: list[str], matcher: ProductMatcher) -> MatchResponse:
    results = []
    for message in messages:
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
