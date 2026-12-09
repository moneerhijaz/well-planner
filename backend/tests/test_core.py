from copy import deepcopy
from math import dist
import pytest
from app.geometry import build_path, resample, max_dls
from app.metrics import integrate
from app.planner import plan, choose_alternatives, valid_geometry
from app.scenario import load_scenario, material


@pytest.fixture(scope="module")
def scenario():
    return load_scenario()


@pytest.fixture(scope="module")
def result(scenario):
    return plan(scenario, scenario["defaultRig"])


def test_vertical(scenario):
    points = [(200, 800, 0), (200, 800, 100)]
    m, _ = integrate(points, scenario)
    assert m["lengthM"] == 100 and m["tvdM"] == 100
    assert max_dls([p for p, _ in resample(points)]) == 0


@pytest.mark.parametrize(
    "points,cost,contact",
    [
        ([(100, 100, 1200), (200, 100, 1200)], 250, 0),
        ([(700, 700, 700), (800, 700, 700)], 700, 0),
        ([(1500, 800, 1425), (1600, 800, 1425)], 250, 100),
    ],
)
def test_integrals(scenario, points, cost, contact):
    m, materials = integrate(points, scenario)
    assert m["costCU"] == pytest.approx(cost)
    assert m["reservoirContactM"] == pytest.approx(contact)
    assert sum(materials.values()) == pytest.approx(100)


def test_layer_boundaries(scenario):
    assert material((0, 0, 450), scenario)[0] == "middle"
    assert material((0, 0, 1050), scenario)[0] == "lower"
    assert material((0, 0, 2000), scenario)[0] == "lower"
    assert material((650, 650, 650), scenario)[0] == "hardRock"


def test_dogleg():
    assert max_dls([(0, 0, 0), (30, 0, 0), (30, 30, 0)]) == pytest.approx(90)
    assert max_dls([(0, 0, 0), (0, 0, 0), (0, 0, 30), (0, 0, 60)]) == 0


def test_resampling_and_tangents():
    dense = build_path((200, 800, 0), 250, 2000, 0, 500, 2050)
    stations = resample(dense)
    assert stations[0] == ((200, 800, 0), 0)
    assert stations[-1][0] == (2050, 800, 1425)
    assert all(b[1] > a[1] for a, b in zip(stations, stations[1:]))
    assert all(
        b[1] - a[1] == pytest.approx(5) for a, b in zip(stations[:-2], stations[1:-1])
    )
    assert dense[2][0] - dense[1][0] < 0.05
    assert dense[-2][2] - dense[-3][2] < 0.05
    assert stations[-1][1] == pytest.approx(
        sum(dist(a, b) for a, b in zip(dense, dense[1:]))
    )


def test_default_tradeoffs(result):
    by_id = {r["id"]: r for r in result["alternatives"]}
    a, b, c = [
        by_id[result["winners"][o]]["metrics"]
        for o in ("shortest", "lowestCost", "maxContact")
    ]
    assert len(by_id) == 3
    assert a["lengthM"] < b["lengthM"]
    assert b["costCU"] < a["costCU"]
    assert c["reservoirContactM"] > max(a["reservoirContactM"], b["reservoirContactM"])
    assert a["hardRockM"] > 500 and b["hardRockM"] == 0
    for metrics, expected in zip(
        (a, b, c), ((2558, 8224, 442), (2764, 5925, 477), (2962, 6464, 825))
    ):
        for key, value in zip(("lengthM", "costCU", "reservoirContactM"), expected):
            assert metrics[key] == pytest.approx(value, abs=8)


def test_accounting(result):
    d = result["diagnostics"]
    assert d["candidateCount"] == 108
    assert d["feasibleCount"] + sum(d["rejectedByReason"].values()) == 108
    assert d["rejectedByReason"]["demo_curvature"] > 0
    for r in result["alternatives"]:
        m = r["metrics"]
        assert sum(r["materialLengthsM"].values()) == pytest.approx(m["lengthM"])
        assert r["points"][-1]["md"] == pytest.approx(m["lengthM"])
        assert m["hardRockM"] <= m["lengthM"] and m["reservoirContactM"] <= m["lengthM"]
        assert m["maxDlsDegPer30M"] <= 10


def test_deterministic_and_moved(scenario, result):
    assert plan(scenario, scenario["defaultRig"]) == result
    moved = plan(scenario, dict(east=450, north=1000, depth=0))
    assert moved != result and moved["alternatives"]
    assert all(
        r["points"][0] == dict(east=450, north=1000, depth=0, md=0)
        for r in moved["alternatives"]
    )


def test_rejections(scenario):
    strict = deepcopy(scenario)
    strict["planner"]["demoMaxDlsDegPer30M"] = 0
    result = plan(strict, strict["defaultRig"])
    assert result["alternatives"] == [] and result["winners"] == {}
    assert result["diagnostics"]["rejectedByReason"]["demo_curvature"] == 108
    start = (200, 800, 0)
    assert not valid_geometry([start, (2500, 800, 1425)], start, scenario)
    assert not valid_geometry(
        [start, (300, 800, 1600), (2050, 800, 1425)], start, scenario
    )


def test_duplicate_winners(result):
    routes, winners = choose_alternatives([result["alternatives"][0]])
    assert len(routes) == 1 and len(routes[0]["categories"]) == 3
    assert len(set(winners.values())) == 1
