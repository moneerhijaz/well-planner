from math import isclose
import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.terrain import (
    generate_scenario,
    surface_depth,
    horizon_depth,
    reservoir_contains,
    in_body,
    radial_scale,
)
from app.scenario import material
from app.planner import plan


@pytest.fixture(scope="module")
def scenario():
    return generate_scenario(42)


@pytest.fixture(scope="module")
def result(scenario):
    return plan(scenario, scenario["defaultRig"])


def test_new_geology_and_seed_replay(scenario):
    assert generate_scenario(42) == scenario
    assert generate_scenario(43)["terrain"] != scenario["terrain"]
    client = TestClient(app)
    a, b = client.get("/api/v1/scenarios/generated"), client.get(
        "/api/v1/scenarios/generated"
    )
    assert a.status_code == b.status_code == 200
    assert a.json()["id"] != b.json()["id"]
    assert a.headers["cache-control"] == "no-store"
    assert (
        client.get("/api/v1/scenarios/generated?seed=42").json()["id"] == scenario["id"]
    )


def test_horizons_and_materials(scenario):
    t = scenario["terrain"]
    assert len(set(t["horizons"][0]["depths"])) > 100
    for x, y in [(0, 0), (2400, 1600), (1200, 800), (123.5, 875.6)]:
        depths = [horizon_depth(scenario, i, x, y) for i in range(4)]
        assert depths == sorted(depths)
        assert material((x, y, depths[0] + 5), scenario)[0] == "upper"
    body = t["hardBodies"][0]
    center = tuple(body["center"][axis] for axis in ("east", "north", "depth"))
    assert in_body(center, body)
    assert material(center, scenario) == ("hardRock", 7)
    unit = (1, 0, 0)
    r = radial_scale(unit, body["phase"], body["amplitude"])
    edge = (center[0] + r * body["radii"]["east"], center[1], center[2])
    assert not in_body((edge[0] + 1, edge[1], edge[2]), body)
    assert in_body((edge[0] - 1, edge[1], edge[2]), body)


@pytest.mark.parametrize("x,y", [(0, 0), (2400, 1600), (2350, 100), (1200, 800)])
def test_any_surface_location(scenario, x, y):
    p = plan(scenario, {"east": x, "north": y, "depth": surface_depth(scenario, x, y)})
    assert p["alternatives"]
    for r in p["alternatives"]:
        assert r["points"][0]["east"] == x and r["points"][0]["north"] == y
        assert r["points"][0]["depth"] == surface_depth(scenario, x, y)
        end = r["points"][-1]
        assert reservoir_contains((end["east"], end["north"], end["depth"]), scenario)


def test_audit_reconstructs_results(result, scenario):
    d = result["diagnostics"]
    assert d["candidateCount"] == 192
    assert d["feasibleCount"] + sum(d["rejectedByReason"].values()) == 192
    trace = result["audit"]["candidates"]
    assert len(trace) == 192
    for candidate in trace:
        failed = [i for i, c in enumerate(candidate["checks"]) if not c["passed"]]
        if failed:
            assert failed == [len(candidate["checks"]) - 1]
            assert candidate["rank"] == {}
        else:
            assert len(candidate["checks"]) == 6 and len(candidate["rank"]) == 3
    for r in result["alternatives"]:
        records = r["calculations"]["integration"]
        assert sum(x["ds"] for x in records) == pytest.approx(r["metrics"]["lengthM"])
        assert sum(x["cost"] for x in records) == pytest.approx(r["metrics"]["costCU"])
        assert sum(x["contact"] for x in records) == pytest.approx(
            r["metrics"]["reservoirContactM"]
        )
        assert max(x["dls"] for x in r["calculations"]["curvature"]) == pytest.approx(
            r["metrics"]["maxDlsDegPer30M"]
        )
        assert all(x["cost"] == pytest.approx(x["ds"] * x["rate"]) for x in records)
    for objective, id in result["winners"].items():
        winner = next(c for c in trace if c["id"] == id)
        assert winner["rank"][objective] == 1
    assert plan(scenario, scenario["defaultRig"]) == result


def test_procedural_api_validation(scenario):
    client = TestClient(app)
    response = client.post(
        "/api/v1/plans",
        json={"scenarioId": scenario["id"], "rig": scenario["defaultRig"]},
    )
    assert response.status_code == 200, response.text
    assert response.json()["audit"]["candidates"]
    assert response.json()["alternatives"][0]["calculations"]["integration"]
    for rig in [
        {"east": 2500, "north": 800, "depth": 0},
        {"east": 200, "north": 800, "depth": 999},
    ]:
        assert (
            client.post(
                "/api/v1/plans", json={"scenarioId": scenario["id"], "rig": rig}
            ).status_code
            == 422
        )


def test_independent_layer_shapes_and_thickness(scenario):
    grids = [h["depths"] for h in scenario["terrain"]["horizons"]]
    for top, bottom in zip(grids, grids[1:]):
        thickness = [b - a for a, b in zip(top, bottom)]
        assert min(thickness) >= 179.99
        assert max(thickness) - min(thickness) > 150
        assert max(bottom) - min(bottom) > 150
