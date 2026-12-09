import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_http():
    assert client.get("/api/v1/health").json() == {"status": "ok"}
    scenario = client.get("/api/v1/scenarios/default").json()
    response = client.post(
        "/api/v1/plans",
        json={"scenarioId": scenario["id"], "rig": scenario["defaultRig"]},
    )
    assert response.status_code == 200
    assert len(response.json()["alternatives"]) == 3
    assert client.get("/openapi.json").status_code == 200


@pytest.mark.parametrize(
    "rig",
    [
        {"east": 99, "north": 800, "depth": 0},
        {"east": 200, "north": 1201, "depth": 0},
        {"east": 200, "north": 800, "depth": 1},
        {"east": "NaN", "north": 800, "depth": 0},
        {"east": "Infinity", "north": 800, "depth": 0},
        {"east": 200, "depth": 0},
    ],
)
def test_invalid(rig):
    assert (
        client.post(
            "/api/v1/plans", json={"scenarioId": "synthetic-01", "rig": rig}
        ).status_code
        == 422
    )


def test_unknown_and_oversize():
    assert (
        client.post(
            "/api/v1/plans",
            json={
                "scenarioId": "unknown",
                "rig": {"east": 200, "north": 800, "depth": 0},
            },
        ).status_code
        == 404
    )
    assert client.post("/api/v1/plans", content=b"x" * 4097).status_code == 413
    assert (
        client.post(
            "/api/v1/plans",
            content='{"scenarioId":"synthetic-01","rig":{"east":NaN,"north":800,"depth":0}}',
            headers={"Content-Type": "application/json"},
        ).status_code
        == 422
    )
