from copy import deepcopy
from math import radians
import pytest
from app.midland import scenario, plan_midland, zone_length, FT
from app.models import OptimizationSettings, PlanResponse
from app.optimization.geometry import fillet, vec, norm, sub
from app.optimization.field import edge_cost, segment_prohibited
from app.optimization.search import astar
from app.optimization.trajectory import validate, lateral, steering_cost
from app.optimization.selection import choose


def flat_field():
    s = scenario()
    s["bounds"] = {"east": [-1500, 2500], "north": [-1500, 2500], "depth": [0, 3000]}
    s["structure"].update(
        northGradient=0, eastGradient=0, amplitudeM=0, northAmplitudeM=0
    )
    s["surface"]["depths"] = [0] * len(s["surface"]["depths"])
    s["costlyBeds"] = []
    for layer in s["layers"]:
        layer["costRate"] = 1
    s["hardRock"]["costRate"] = 50
    return s


def settings(**kw):
    return OptimizationSettings(**kw).model_dump()


def test_straight_and_curvature_limited_arcs():
    s = flat_field()
    radius = 30.48 / radians(8)
    straight = fillet(s, [(0, 0, 0), (0, 0, 1000)], radius, 3.048)
    assert max(p["dlsDegPer100Ft"] for p in straight) == 0
    curve = fillet(s, [(0, 0, 0), (0, 0, 1000), (1000, 0, 1000)], radius, 3.048)
    assert max(p["dlsDegPer100Ft"] for p in curve) == pytest.approx(8)
    assert curve[0]["inclinationDeg"] == 0
    assert curve[-1]["inclinationDeg"] == pytest.approx(90)
    assert norm(sub(vec(curve[-1]), (1000, 0, 1000))) < 1e-6
    penalty, curvature, _, _ = steering_cost(curve, settings())
    assert penalty > 0 and curvature == pytest.approx(90)
    with pytest.raises(ValueError, match="overlapping_curvature_arcs"):
        fillet(s, [(0, 0, 0), (0, 0, 50), (50, 0, 50)], radius, 3)


def test_3d_search_discovers_a_cheaper_geological_bypass():
    s = flat_field()
    body = deepcopy(s["oilPatches"][0])
    body.update(
        id="expensive",
        center={"east": 0, "north": 0, "depth": 900},
        radii={"east": 260, "north": 260, "depth": 300},
        amplitude=0,
        azimuthDeg=0,
    )
    s["costlyBeds"] = [body]
    start = (0, 0, 150)
    goal = (0, 0, 1650)
    direct = edge_cost(s, start, goal)
    path, expanded = astar(
        s,
        start,
        goal,
        (0, 0, 1),
        (0, 0, 1),
        settings(resolutionM=150, maxSearchNodes=6000),
    )
    assert path is not None and expanded > 0
    actual = sum(edge_cost(s, a, b) for a, b in zip(path, path[1:]))
    assert actual < direct * 0.5
    assert any(abs(p[0]) > 250 or abs(p[1]) > 250 for p in path)
    # Expensive rock remains traversable; a prohibited box is a hard exclusion.
    assert direct < float("inf")
    s["prohibitedRegions"] = [
        {"east": [-300, 300], "north": [-300, 300], "depth": [899, 900]}
    ]
    assert segment_prohibited(s, start, goal)
    assert edge_cost(s, start, goal) == float("inf")


def test_corridor_expansion_is_checked_on_continuous_geometry():
    s = flat_field()
    s["reservoir"]["depth"] = [990, 1010]
    s["oilPatches"][0]["center"].update(east=1000, north=0, depth=1000)
    s["oilPatches"][0]["radii"].update(east=800, north=800)
    reference = [(0, 0, 0), (0, 0, 1000), (1000, 0, 1000)]
    points = fillet(s, reference, 30.48 / radians(8), 3.048)
    with pytest.raises(ValueError, match="deviation_corridor"):
        validate(s, points, settings(), points[-1]["md"], reference, 1)
    deviation = validate(s, points, settings(), points[-1]["md"], reference, 150)
    assert 30 < deviation < 150
    with pytest.raises(ValueError, match="dogleg_limit"):
        validate(s, points, settings(maxDlsDegPer100Ft=4), points[-1]["md"])


def candidate(id, cost, contact, method="autonomous"):
    return {
        "id": id,
        "parameters": {"method": method},
        "metrics": {
            "costCU": cost,
            "reservoirContactM": contact,
            "lateralInZoneM": contact,
            "directionChanges": 0,
            "cumulativeCurvatureDeg": 90,
        },
    }


def test_near_maximum_full_contact_selection_and_shared_winners():
    candidates = [
        candidate("short", 1, 300),
        candidate("baseline", 15, 700, "traditional"),
        candidate("near", 20, 950),
        candidate("maximum", 30, 1000),
    ]
    routes, winners, maximum = choose(candidates, settings())
    assert maximum == 1000 and winners == {
        "simple": "baseline",
        "lowestCost": "near",
        "maxContact": "maximum",
    }
    _, winners, _ = choose(candidates, settings(contactFraction=1))
    assert winners["lowestCost"] == winners["maxContact"] == "maximum"
    candidates.append(candidate("equal-contact-cheaper", 25, 999.95))
    _, winners, _ = choose(candidates, settings(contactFraction=1))
    assert winners["maxContact"] == winners["lowestCost"] == "equal-contact-cheaper"


def test_full_lateral_cap_footprint_prohibition_and_overlap():
    s = flat_field()
    s["reservoir"]["depth"] = [990, 1010]
    body = s["oilPatches"][0]
    body["center"].update(east=0, north=0, depth=1000)
    body["radii"].update(east=200, north=200)
    body["amplitude"] = 0
    body["azimuthDeg"] = 0
    heel = dict(
        east=0,
        north=0,
        depth=1000,
        md=1200,
        inclinationDeg=90,
        azimuthDeg=90,
        dlsDegPer100Ft=0,
        phase="landing",
    )
    tail, reason = lateral(s, heel, settings(maxLateralM=100))
    assert reason == "maximum_lateral_length" and tail[-1]["md"] - heel[
        "md"
    ] == pytest.approx(100)
    tail, reason = lateral(s, heel, settings(maxLateralM=1000))
    assert reason == "reservoir_footprint_boundary" and tail[-1][
        "east"
    ] == pytest.approx(200, abs=0.002)
    original = zone_length(s, heel, tail[-1])
    s["oilPatches"].append(deepcopy(body))
    assert zone_length(s, heel, tail[-1]) == pytest.approx(original)
    s["prohibitedRegions"] = [
        {"east": [50, 50.01], "north": [-10, 10], "depth": [990, 1010]}
    ]
    tail, reason = lateral(s, heel, settings(maxLateralM=1000))
    assert reason == "prohibited_region" and tail[-1]["east"] == pytest.approx(
        50, abs=0.002
    )


@pytest.fixture(scope="module")
def optimized():
    s = scenario()
    from unittest.mock import patch

    # Autonomous planning must not call the old lattice search or fillet repair.
    with patch(
        "app.optimization.search.astar", side_effect=AssertionError("grid search")
    ), patch(
        "app.optimization.geometry.fillet", side_effect=AssertionError("post smoothing")
    ):
        p = plan_midland(
            s,
            s["defaultRig"],
            settings=settings(maxEvaluations=32, maxSearchNodes=3500, maxRuntimeS=30),
        )
    PlanResponse.model_validate(p)
    return s, p


def test_autonomous_final_geometry_and_cost_reconcile(optimized):
    s, p = optimized
    assert set(p["winners"]) == {"simple", "lowestCost", "maxContact"}
    assert any(r["parameters"]["method"] == "autonomous" for r in p["alternatives"])
    assert (
        p["optimization"]["referenceCount"] >= 1
        and p["optimization"]["smoothingAttempts"] == 0
        and p["optimization"]["generatedMotions"] > 0
        and p["optimization"]["searchAlgorithm"] == "hybrid_astar_3d"
    )
    assert p["diagnostics"]["candidateCount"] == p["diagnostics"][
        "feasibleCount"
    ] + sum(p["diagnostics"]["rejectedByReason"].values())
    for r in p["alternatives"]:
        m = r["metrics"]
        if r["parameters"]["method"] == "autonomous":
            assert m["cumulativeCurvatureDeg"] <= 180 + 1e-5
        review = r["review"]
        if r["parameters"]["method"] == "autonomous":
            from app.optimization.drillability import validate_survey
            from math import degrees

            steering = validate_survey(s, r["points"])
            assert sum(
                step["azimuthTravelDeg"] for step in review["steps"]
            ) == pytest.approx(degrees(steering.heading_travel), abs=1e-5)
        kickoff_index = next(
            i
            for i, station in enumerate(r["points"])
            if station["inclinationDeg"] > 1e-7
        )
        assert m["kopM"] == pytest.approx(
            r["points"][kickoff_index - 1]["depth"], abs=1e-8
        )
        assert m["costCU"] == pytest.approx(
            m["materialCostCU"] + m["steeringPenaltyCU"]
        )
        assert m["maxDlsDegPer30M"] * 30.48 / 30 <= 8 + 1e-6
        assert review["reconstructionErrorM"] < 1e-6
        assert review["costBalanceCU"] < 1e-6 and review["materialBalanceM"] < 1e-6
        assert review["halfStepTotalDifferenceCU"] < 0.05
        assert r["parameters"]["lateralStopReason"] not in ("scope", None)
    cheap = next(r for r in p["alternatives"] if r["id"] == p["winners"]["lowestCost"])
    assert (
        cheap["metrics"]["reservoirContactM"] + 0.1
        >= p["optimization"]["requiredContactM"]
    )
    assert p["optimization"]["pareto"] and any(
        x["frontier"] for x in p["optimization"]["pareto"]
    )


def test_infeasible_baseline_is_reported():
    s = scenario()
    s["prohibitedRegions"] = [s["bounds"]]
    p = plan_midland(
        s, s["defaultRig"], settings=settings(method="traditional", maxEvaluations=8)
    )
    assert not p["alternatives"] and "simple" in p["optimization"]["unavailable"]


def test_traditional_explores_landings_and_keeps_simple_steering_objective():
    s = scenario()
    # Keep the original smooth-footprint regression fixture: changing geology
    # can legitimately change whether the objective winners share a route.
    for body in s["oilPatches"]:
        body["outlineSegments"] = 0
    discovered = {}

    def collect(_, candidates):
        discovered.update((r["id"], r) for r in candidates)

    p = plan_midland(
        s,
        s["defaultRig"],
        settings=settings(method="traditional", maxEvaluations=40),
        on_progress=collect,
    )
    assert p["diagnostics"]["candidateCount"] == 40
    assert len(discovered) > 10
    landings = [vec(r["parameters"]["landing"]) for r in discovered.values()]
    assert max(norm(sub(a, b)) for a in landings for b in landings) > 300
    simple = discovered[p["winners"]["simple"]]
    contact = discovered[p["winners"]["maxContact"]]
    # This fixture has a gentler baseline and a different contact winner; the
    # general selection tests still permit genuinely shared objective winners.
    assert simple["id"] != contact["id"]
    assert (
        simple["metrics"]["squaredCurvaturePerM"]
        < contact["metrics"]["squaredCurvaturePerM"]
    )
    cheap = discovered[p["winners"]["lowestCost"]]
    assert (
        cheap["metrics"]["reservoirContactM"] + 0.1
        >= p["optimization"]["requiredContactM"]
    )


def test_wide_search_defaults():
    config = settings()
    assert config["maxEvaluations"] == 240
    assert config["maxSearchNodes"] == 12000
    assert config["maxRuntimeS"] == 120


def test_budget_diagnostics_name_the_limit_actually_reached():
    s = scenario()
    p = plan_midland(
        s, s["defaultRig"], settings=settings(method="traditional", maxEvaluations=8)
    )
    assert p["optimization"]["budgetExhausted"]
    assert p["optimization"]["referenceRejections"] == {"evaluation_budget": 1}
    p = plan_midland(
        s,
        s["defaultRig"],
        settings=settings(maxEvaluations=200, maxSearchNodes=200, maxRuntimeS=60),
    )
    assert p["optimization"]["expandedNodes"] == 200
    assert p["optimization"]["referenceRejections"] == {"state_budget": 1}
