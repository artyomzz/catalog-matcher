from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_match_endpoint_returns_expected_shape() -> None:
    response = client.post(
        "/match",
        json={"messages": ["бита ph2 50 мм"]},
    )

    assert response.status_code == 200
    assert response.json() == {
        "results": [
            {
                "message": "бита ph2 50 мм",
                "status": "matched",
                "candidates": [{"sku": "BIT-0005", "confidence": 0.94}],
            }
        ]
    }


def test_match_endpoint_accepts_empty_batch() -> None:
    response = client.post("/match", json={"messages": []})

    assert response.status_code == 200
    assert response.json() == {"results": []}


def test_match_endpoint_handles_multiple_messages() -> None:
    response = client.post(
        "/match",
        json={
            "messages": [
                "кабель шввп 2х0.5 сколько за метр",
                "нужен кабель",
                "где находится ваш магазин",
            ]
        },
    )

    assert response.status_code == 200
    results = response.json()["results"]
    assert [item["status"] for item in results] == ["matched", "ambiguous", "not_found"]
    assert results[0]["candidates"][0]["sku"] == "KAB-0017"
