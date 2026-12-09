import json
from fastapi.testclient import TestClient
from app.main import app
from app.midland import scenario
from app.models import PlanResponse


def test_live_candidates_and_valid_final_plan():
    s = scenario()
    with TestClient(app) as client:
        response = client.post(
            "/api/v1/plans",
            headers={"Accept": "application/x-ndjson"},
            json={
                "scenarioId": s["id"],
                "rig": s["defaultRig"],
                "settings": {"maxEvaluations": 40, "maxRuntimeS": 45},
            },
        )
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("application/x-ndjson")
    messages = [json.loads(line) for line in response.text.splitlines()]
    previews = [m for m in messages if m["type"] == "progress" and m["paths"]]
    assert len(previews) > 1
    assert all(len(p["points"]) > 2 for m in previews for p in m["paths"])
    assert all(m["checked"] >= m["feasible"] for m in previews)
    drawn = [p for m in messages if m["type"] == "progress" for p in m["candidates"]]
    assert drawn
    assert {p["kind"] for p in drawn} >= {"reference", "smoothed"}
    assert len({p["id"] for p in drawn}) == len(drawn)
    assert len(drawn) >= previews[-1]["feasible"]
    assert any(m.get("phase") == "Checking selected routes" for m in messages)
    assert messages[-1]["type"] == "result"
    result = PlanResponse.model_validate(messages[-1]["plan"])
    assert drawn == messages[-1]["plan"]["optimization"]["paths"]
    assert result.optimization.searchAlgorithm == "hybrid_astar_3d"
    assert result.optimization.generatedMotions > 0
    assert 1 <= len(result.alternatives) <= 3
    assert {p["category"]: p["id"] for p in previews[-1]["paths"]} == result.winners
    assert {p["category"] for p in previews[-1]["paths"]} == {
        "simple",
        "lowestCost",
        "maxContact",
    }


def test_stream_reports_invalid_rig_without_result():
    s = scenario()
    with TestClient(app) as client:
        response = client.post(
            "/api/v1/plans",
            headers={"Accept": "application/x-ndjson"},
            json={"scenarioId": s["id"], "rig": {"east": 1e7, "north": 0, "depth": 0}},
        )
    messages = [json.loads(line) for line in response.text.splitlines()]
    assert messages[-1]["type"] == "error"
    assert not any(m["type"] == "result" for m in messages)


def test_disconnect_stops_worker(monkeypatch):
    import asyncio
    from threading import Event
    import app.plan_stream as module

    release = Event()
    stopped = Event()
    continued = Event()

    def waiting_plan(
        s, rig, progress, on_candidate=None, settings=None, on_artifact=None
    ):
        try:
            release.wait(2)
            progress(1, [])
            continued.set()
        finally:
            stopped.set()

    monkeypatch.setattr(module, "plan_midland", waiting_plan)

    async def disconnect():
        response = module.stream_plan({}, {})
        await anext(response.body_iterator)
        await response.body_iterator.aclose()
        release.set()

    asyncio.run(disconnect())
    assert stopped.wait(2)
    assert not continued.is_set()
