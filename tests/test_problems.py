from uuid import uuid4

from helpers import client, admin_headers


def test_create_and_get_problem() -> None:
    admin = admin_headers()
    payload = {
        "title": "Two Sum",
        "description": "Find two numbers that add up to target",
        "time_limit_sec": 1.0,
        "memory_limit_kb": 65536,
        "is_visible": True,
        "difficulty": "easy",
    }
    response = client.post("/problems/", json=payload, headers=admin)
    assert response.status_code == 201
    created = response.json()

    response = client.get(f"/problems/{created['id']}", headers=admin)
    assert response.status_code == 200
    assert response.json()["title"] == "Two Sum"


def test_get_missing_problem_returns_404() -> None:
    response = client.get(f"/problems/{uuid4()}", headers=admin_headers())
    assert response.status_code == 404

    