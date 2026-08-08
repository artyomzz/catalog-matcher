from app.matcher import Candidate, MatchResult
from app.service import match_messages


class StubMatcher:
    def __init__(self, results: dict[str, MatchResult]) -> None:
        self.results = results

    def match(self, message: str) -> MatchResult:
        return self.results[message]


def test_match_messages_accepts_empty_batch() -> None:
    matcher = StubMatcher({})

    response = match_messages([], matcher)

    assert response.model_dump() == {"results": []}


def test_match_messages_maps_multiple_results_to_response_schema() -> None:
    matcher = StubMatcher(
        {
            "бита ph2 50 мм": MatchResult(
                message="бита ph2 50 мм",
                status="matched",
                candidates=[Candidate(sku="BIT-0005", confidence=0.94)],
            ),
            "нужен кабель": MatchResult(
                message="нужен кабель",
                status="ambiguous",
                candidates=[
                    Candidate(sku="KAB-0010", confidence=0.62),
                    Candidate(sku="KAB-0017", confidence=0.58),
                ],
            ),
        }
    )

    response = match_messages(["бита ph2 50 мм", "нужен кабель"], matcher)

    assert response.model_dump() == {
        "results": [
            {
                "message": "бита ph2 50 мм",
                "status": "matched",
                "candidates": [{"sku": "BIT-0005", "confidence": 0.94}],
            },
            {
                "message": "нужен кабель",
                "status": "ambiguous",
                "candidates": [
                    {"sku": "KAB-0010", "confidence": 0.62},
                    {"sku": "KAB-0017", "confidence": 0.58},
                ],
            },
        ]
    }
