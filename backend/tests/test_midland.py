from math import pi
from copy import deepcopy
import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.midland import (
    FT,
    scenario,
    offset,
    in_zone,
    minimum_curvature,
    profile,
    legacy_plan_midland as plan_midland,
    zone_length,
    surface_depth,
    bed_contains,
    footprint_residual,
    evaluate,
    choose_midland_alternatives,
)


def test_straight_and_wrap():
    delta, beta = minimum_curvature(100 * FT, 0, 0, 0, 180)
    assert delta == pytest.approx((0, 0, 100 * FT))
    assert beta == 0
    delta, beta = minimum_curvature(100 * FT, 90, 359, 90, 1)
    assert beta * 180 / pi == pytest.approx(2)
    assert delta[0] == pytest.approx(0, abs=1e-12)
    assert delta[1] > 30


def test_reference_circular_build():
    s = scenario()
    s["defaultRig"]["depth"] = 0  # Flat-datum analytic reference.
    s["structure"]["northGradient"] = 0
    s["structure"]["amplitudeM"] = 0
    p, kop, heel = profile(s, s["defaultRig"], 8, 0)
    radius = 18000 / (pi * 8)
    assert kop / FT == pytest.approx(8500 - radius)
    assert heel / FT == pytest.approx(8500 - radius + 1125)
    assert p[-1]["md"] / FT == pytest.approx(8500 - radius + 1125 + 7500)
    assert p[-1]["depth"] / FT == pytest.approx(8500)
    assert p[-1]["north"] / FT == pytest.approx(radius + 7500)
    assert max(v["dlsDegPer100Ft"] for v in p) == pytest.approx(8)
    assert all(b["md"] > a["md"] for a, b in zip(p, p[1:]))


def test_order_and_target_crossing():
    s = scenario()
    for patch in s["oilPatches"]:
        e, n = patch["center"]["east"], patch["center"]["north"]
        shift = offset(s, e, n)
        assert all(
            a["maxDepth"] + shift == b["minDepth"] + shift
            for a, b in zip(s["layers"], s["layers"][1:])
        )
        assert in_zone(s, dict(east=e, north=n, depth=8500 * FT + shift))
        assert not in_zone(s, dict(east=e, north=n, depth=8531 * FT + shift))
        a = dict(east=e, north=n, depth=8400 * FT + shift, md=0)
        b = dict(east=e, north=n, depth=8600 * FT + shift, md=200 * FT)
        assert zone_length(s, a, b) / FT == pytest.approx(60)
    # A known circular footprint measures only the part of a horizontal chord in oil.
    s["structure"].update(
        northGradient=0, eastGradient=0, amplitudeM=0, northAmplitudeM=0
    )
    patch = s["oilPatches"][0]
    patch.update(
        center=dict(east=0, north=0, depth=8500 * FT),
        radii=dict(east=100, north=100, depth=30 * FT),
        amplitude=0,
        azimuthDeg=0,
    )
    s["oilPatches"] = [patch]
    a = dict(east=-200, north=0, depth=8500 * FT, md=0)
    b = dict(east=200, north=0, depth=8500 * FT, md=400)
    assert zone_length(s, a, b) == pytest.approx(200, abs=1e-5)


def test_planner_and_objectives():
    s = scenario()
    p = plan_midland(s, s["defaultRig"])
    q = plan_midland(s, s["defaultRig"])
    assert p == q
    assert set(p["winners"]) == {"lowestCost", "maxContact"}
    assert len(p["alternatives"]) == 2
    assert p["winners"]["lowestCost"] != p["winners"]["maxContact"]
    assert p["diagnostics"]["candidateCount"] >= 150
    assert (
        p["diagnostics"]["feasibleCount"]
        + sum(p["diagnostics"]["rejectedByReason"].values())
        == p["diagnostics"]["candidateCount"]
    )
    for r in p["alternatives"]:
        m = r["metrics"]
        assert sum(r["materialLengthsM"].values()) == pytest.approx(m["mdM"])
        assert 1000 <= m["lateralLengthM"] / FT <= 7500 + 1e-6
        assert any(
            station["phase"] == "hold" and 0 < station["inclinationDeg"] < 90
            for station in r["points"]
        )
        assert m["kopM"] <= 1000
        assert m["lateralInZonePercent"] == pytest.approx(
            100 * m["lateralInZoneM"] / m["lateralLengthM"]
        )
        assert m["maxDlsDegPer30M"] * 30.48 / 30 <= 8 + 1e-8
        assert in_zone(s, r["parameters"]["landing"])
        assert in_zone(s, r["points"][-1])
    moved = plan_midland(
        s, dict(east=100 * FT, north=0, depth=surface_depth(s, 100 * FT, 0))
    )
    assert moved["alternatives"][0]["points"][0]["east"] == 100 * FT
    assert moved["alternatives"][0]["metrics"] != p["alternatives"][0]["metrics"]
    s["planner"]["demoMaxDlsDegPer30M"] = 1
    assert not plan_midland(s, s["defaultRig"])["alternatives"]


def test_api():
    c = TestClient(app)
    s = c.get("/api/v1/scenarios/midland")
    assert s.status_code == 200
    r = c.post(
        "/api/v1/plans",
        json={"scenarioId": s.json()["id"], "rig": s.json()["defaultRig"]},
    )
    assert r.status_code == 200
    assert r.json()["alternatives"][0]["points"][1]["inclinationDeg"] == 0
    assert (
        c.post(
            "/api/v1/plans",
            json={
                "scenarioId": s.json()["id"],
                "rig": dict(east=1000, north=0, depth=0),
            },
        ).status_code
        == 422
    )


def test_seeded_terrain_and_plan_replay():
    s = scenario(42, "ridges")
    assert s == scenario(42, "ridges")
    assert s["surface"]["depths"] != scenario(99, "ridges")["surface"]["depths"]
    assert s["surface"]["depths"] != scenario(42, "flat")["surface"]["depths"]
    assert s["structure"] != scenario(99)["structure"]
    surface = s["surface"]
    assert len(surface["depths"]) == surface["columns"] * surface["rows"]
    for j in range(surface["rows"]):
        north = s["bounds"]["north"][0] + j / (surface["rows"] - 1) * (
            s["bounds"]["north"][1] - s["bounds"]["north"][0]
        )
        for i in range(surface["columns"]):
            east = s["bounds"]["east"][0] + i / (surface["columns"] - 1) * (
                s["bounds"]["east"][1] - s["bounds"]["east"][0]
            )
            shift = offset(s, east, north)
            assert (
                s["layers"][8]["minDepth"] + shift
                < s["reservoir"]["depth"][0] + shift
                < s["reservoir"]["depth"][1] + shift
                < s["layers"][8]["maxDepth"] + shift
            )
    c = TestClient(app)
    response = c.get("/api/v1/scenarios/midland?seed=42&shape=ridges")
    assert response.status_code == 200
    assert response.json()["surface"] == s["surface"]
    result = c.post(
        "/api/v1/plans", json={"scenarioId": s["id"], "rig": s["defaultRig"]}
    )
    assert result.status_code == 200
    assert result.json()["alternatives"]
    for route in result.json()["alternatives"]:
        assert in_zone(s, route["parameters"]["landing"])
        assert in_zone(s, route["points"][-1])
    assert c.get("/api/v1/scenarios/midland?shape=unknown").status_code == 422
    assert c.get("/api/v1/scenarios/midland?seed=-1").status_code == 422


@pytest.mark.parametrize(
    "east,north",
    [(-1500, -1000), (2500, 10500), (-1500, 10500), (2500, -1000), (500, 4500)],
)
def test_full_surface_rig_and_adaptive_heading(east, north):
    s = scenario(42)
    rig = dict(
        east=east * FT, north=north * FT, depth=surface_depth(s, east * FT, north * FT)
    )
    p = plan_midland(s, rig)
    assert p["diagnostics"]["candidateCount"] >= 300
    for route in p["alternatives"]:
        first = route["points"][0]
        assert all(first[k] == rig[k] for k in rig)
        assert (
            route["metrics"]["maxDlsDegPer30M"]
            <= s["planner"]["demoMaxDlsDegPer30M"] + 1e-8
        )
        assert any(station["phase"] == "hold" for station in route["points"])
        # Localized patches can lie north or south of a moved rig. Validate
        # actual landing membership rather than assuming one target heading.
        assert in_zone(s, route["parameters"]["landing"])
        assert in_zone(s, route["points"][-1])


def test_absent_oil_and_changed_dip():
    empty = scenario(1)
    assert not empty["hasOil"]
    assert not in_zone(
        empty, dict(east=0, north=0, depth=8500 * FT + offset(empty, 0, 0))
    )
    p = plan_midland(empty, empty["defaultRig"])
    assert p["alternatives"] == [] and p["diagnostics"]["candidateCount"] == 0
    assert "No oil target" in p["warnings"][0]
    s = scenario(42)
    assert s["hasOil"]
    assert abs(s["structure"]["northGradient"]) >= 0.025
    c = TestClient(app)
    response = c.post(
        "/api/v1/plans", json={"scenarioId": empty["id"], "rig": empty["defaultRig"]}
    )
    assert response.status_code == 200 and response.json()["alternatives"] == []


def test_localized_oil_and_dynamic_costly_beds():
    s = scenario(0)
    other = scenario(42)
    assert 7 <= len(s["costlyBeds"]) <= 10
    assert s["costlyBeds"] != other["costlyBeds"]
    assert len(set(l["color"] for l in s["layers"])) == 11
    assert s["oilPatches"] and not scenario(1)["oilPatches"]
    # Corner of the domain has the same target depth but is not oil-bearing.
    e, n = s["bounds"]["east"][0], s["bounds"]["north"][0]
    assert not in_zone(s, dict(east=e, north=n, depth=8500 * FT + offset(s, e, n)))
    world_area = (s["bounds"]["east"][1] - s["bounds"]["east"][0]) * (
        s["bounds"]["north"][1] - s["bounds"]["north"][0]
    )
    assert (
        sum(
            pi * b["radii"]["east"] * b["radii"]["north"] * (1 + b["amplitude"]) ** 2
            for b in s["oilPatches"]
        )
        < world_area * 0.5
    )
    for body in s["costlyBeds"]:
        c = body["center"]
        assert bed_contains(body, c["east"], c["north"], c["depth"])
        assert not bed_contains(body, c["east"] + 5000, c["north"], c["depth"])
    # Overlapping costly volumes replace the base rate once, never twice.
    c = s["costlyBeds"][0]["center"]
    points = [
        dict(
            east=c["east"],
            north=c["north"],
            depth=c["depth"] + offset(s, c["east"], c["north"]) + i,
            md=i,
            phase="hold",
            dlsDegPer100Ft=0,
        )
        for i in range(11)
    ]
    s["costlyBeds"] = [s["costlyBeds"][0]]
    metrics, _ = evaluate(s, points, 0, 0)
    s["costlyBeds"] *= 2
    duplicate, _ = evaluate(s, points, 0, 0)
    assert metrics["costCU"] == duplicate["costCU"] == 10 * s["hardRock"]["costRate"]


def test_cost_contact_ranking_and_shared_winner():
    def candidate(id, cost, contact):
        return dict(id=id, metrics=dict(costCU=cost, lateralInZoneM=contact))

    candidates = [
        candidate("cheap-short", 100, 10),
        candidate("efficient", 200, 100),
        candidate("contact", 1000, 200),
    ]
    routes, winners = choose_midland_alternatives(candidates)
    assert winners == {"lowestCost": "cheap-short", "maxContact": "contact"}
    assert len(routes) == 2
    # Increasing contact winner cost cannot change maximum-contact ranking.
    candidates[-1]["metrics"]["costCU"] = 100000
    assert choose_midland_alternatives(candidates)[1]["maxContact"] == "contact"
    routes, winners = choose_midland_alternatives([candidate("both", 100, 200)])
    assert len(routes) == 1 and set(winners.values()) == {"both"}
    assert set(routes[0]["categories"]) == {"lowestCost", "maxContact"}


def test_costly_beds_increase_actual_route_cost():
    s = scenario()
    points, kop, heel = profile(s, s["defaultRig"], 8, 0)
    # Place a bed directly on a known route station and compare identical geometry.
    p = points[len(points) // 3]
    s["costlyBeds"][0]["center"] = dict(
        east=p["east"],
        north=p["north"],
        depth=p["depth"] - offset(s, p["east"], p["north"]),
    )
    expensive, _ = evaluate(s, points, kop, heel)
    clear = deepcopy(s)
    clear["costlyBeds"] = []
    cheap, _ = evaluate(clear, points, kop, heel)
    assert expensive["hardRockM"] > 0
    assert expensive["costCU"] > cheap["costCU"]
    assert expensive["lateralInZoneM"] == cheap["lateralInZoneM"]


def test_oil_frequency_and_terrain_relief():
    counts = [len(scenario(seed)["oilPatches"]) for seed in range(20)]
    assert [counts.count(n) for n in (0, 1, 2)] == [8, 11, 1]
    relief = {}
    for shape in ("flat", "rolling", "ridges"):
        s = scenario(42, shape)
        d = s["surface"]["depths"]
        relief[shape] = max(d) - min(d)
        assert min(d) >= s["bounds"]["depth"][0]
    assert relief["flat"] < 4
    assert 150 < relief["rolling"] < 300
    assert relief["ridges"] > 600


def test_shared_best_gets_a_distinct_cost_alternative():
    candidates = [
        dict(id="best-both", metrics=dict(costCU=100, lateralInZoneM=200)),
        dict(id="alternate", metrics=dict(costCU=120, lateralInZoneM=100)),
    ]
    routes, winners = choose_midland_alternatives(candidates)
    assert len(routes) == 2
    assert winners == {"lowestCost": "alternate", "maxContact": "best-both"}


def test_published_build_example_and_near_straight_stability():
    # Roman Shor, Directional Drilling Calculations §12.3.5.
    delta, beta = minimum_curvature(900 * FT, 0, 135, 45, 135)
    assert delta[2] / FT == pytest.approx(810.3, abs=0.2)
    assert delta[0] / FT == pytest.approx(237.3, abs=0.2)
    assert delta[1] == pytest.approx(-delta[0])
    assert beta * 180 / pi * 100 / 900 == pytest.approx(5)
    delta, beta = minimum_curvature(30, 47, 359.99, 47, 359.99)
    assert beta == 0
    assert sum(x * x for x in delta) ** 0.5 == pytest.approx(30)


def test_material_boundary_integration_known_lengths():
    s = scenario()
    s["structure"].update(
        northGradient=0, eastGradient=0, amplitudeM=0, northAmplitudeM=0
    )
    s["costlyBeds"] = []
    s["layers"] = [
        dict(id="upper", minDepth=0, maxDepth=10, costRate=2),
        dict(id="lower", minDepth=10, maxDepth=30, costRate=4),
    ]
    points = [
        dict(east=0, north=0, depth=d, md=md, phase="hold", dlsDegPer100Ft=0)
        for d, md in ((5, 0), (15, 20))
    ]
    m, lengths = evaluate(s, points, 0, 0)
    assert m["costCU"] == pytest.approx(60, abs=0.003)
    assert lengths["upper"] == pytest.approx(10, abs=0.001)
    assert sum(lengths.values()) == pytest.approx(20)


def test_lateral_cap_and_boundary_setback():
    from app.midland import directional_profile, direction

    s = scenario()
    s["structure"].update(
        northGradient=0, eastGradient=0, amplitudeM=0, northAmplitudeM=0
    )
    body = s["oilPatches"][0]
    body.update(
        center=dict(east=0, north=1500, depth=8500 * FT),
        radii=dict(east=50000, north=50000, depth=30 * FT),
        amplitude=0,
        azimuthDeg=0,
    )
    points, kop, heel = directional_profile(s, s["defaultRig"], 5, 0, 300, 30, 0)
    assert points[-1]["md"] - heel == pytest.approx(7500 * FT)
    body["radii"].update(east=2000, north=2000)
    points, kop, heel = directional_profile(s, s["defaultRig"], 5, 0, 300, 30, 0)
    end = points[-1]
    assert in_zone(s, end)
    tangent = direction(end["inclinationDeg"], end["azimuthDeg"])
    beyond = {
        k: end[k] + v * 1.1 * FT for k, v in zip(("east", "north", "depth"), tangent)
    }
    assert not in_zone(s, beyond)


def test_review_reconciles_actual_path_and_cost():
    s = scenario()
    p = plan_midland(s, s["defaultRig"])
    assert p["diagnostics"]["candidateCount"] == p["diagnostics"][
        "feasibleCount"
    ] + sum(p["diagnostics"]["rejectedByReason"].values())
    for route in p["alternatives"]:
        r, m = route["review"], route["metrics"]
        assert [step["phase"] for step in r["steps"]] == [
            "vertical",
            "build",
            "hold",
            "build",
            "lateral",
        ]
        assert sum(step["lengthM"] for step in r["steps"]) == pytest.approx(m["mdM"])
        assert sum(step["costCU"] for step in r["steps"]) == pytest.approx(
            m["costCU"], abs=1e-6
        )
        assert sum(step["contactM"] for step in r["steps"]) == pytest.approx(
            m["lateralInZoneM"], abs=1e-5
        )
        assert r["materialBalanceM"] < 1e-6 and r["costBalanceCU"] < 1e-6
        assert r["reconstructionErrorM"] < 1e-6
        assert r["halfStepCostDifferenceCU"] < m["costCU"] * 0.001
        assert r["halfStepContactDifferenceM"] < 0.01
        assert r["minGroundClearanceM"] >= -0.01
        records = route["calculations"]["integration"]
        assert records[-1]["cumulativeCost"] == pytest.approx(m["costCU"], abs=1e-6)
        assert records[-1]["cumulativeContact"] == pytest.approx(
            m["lateralInZoneM"], abs=1e-5
        )


def test_rock_specific_detour_preserves_target_and_is_only_worthwhile_at_high_rate():
    from math import atan2, degrees
    from app.midland import directional_profile
    from app.midland_detours import crossed_hold_beds, detour_profile

    s = scenario()
    center = s["oilPatches"][0]["center"]
    heading = degrees(atan2(center["east"], center["north"])) % 360
    points, kop, heel = directional_profile(
        s, s["defaultRig"], 5, heading, 300, 15, -15
    )
    direct, lengths = evaluate(s, points, kop, heel)
    source = dict(id="direct", points=points, metrics=direct, materialLengthsM=lengths)
    body, lo, hi = crossed_hold_beds(s, source)[0]
    steered, newkop, newheel = detour_profile(s, source, (lo, hi), -30)
    detour, _ = evaluate(s, steered, newkop, newheel)
    assert detour["costCU"] < direct["costCU"]
    assert detour["mdM"] > direct["mdM"]
    assert detour["hardRockM"] < direct["hardRockM"]
    assert detour["lateralInZoneM"] == pytest.approx(direct["lateralInZoneM"], abs=0.01)
    assert max(p["dlsDegPer100Ft"] for p in steered) <= 8 + 1e-8
    assert max(abs((p["azimuthDeg"] - heading + 180) % 360 - 180) for p in steered) > 20
    assert all(
        steered[-1][k] == pytest.approx(points[-1][k], abs=0.01)
        for k in ("east", "north", "depth")
    )
    # If crossing that material is cheap, the same detour adds cost instead.
    s["hardRock"]["costRate"] = 0.1
    cheap_direct, _ = evaluate(s, points, kop, heel)
    cheap_detour, _ = evaluate(s, steered, newkop, newheel)
    assert cheap_detour["costCU"] > cheap_direct["costCU"]


def test_maximum_contact_compares_oil_targets_independent_of_cost():
    from app.midland import summarize_targets

    s = scenario(42)
    candidates = []
    for i, body in enumerate(s["oilPatches"]):
        candidates.append(
            dict(
                id=f"target-{i}",
                parameters=dict(landing=body["center"]),
                metrics=dict(
                    costCU=100 if i == 0 else 10000, lateralInZoneM=10 if i == 0 else 20
                ),
            )
        )
    routes, winners = choose_midland_alternatives(candidates)
    targets = summarize_targets(s, candidates, winners)
    assert winners["lowestCost"] == "target-0"
    assert winners["maxContact"] == "target-1"
    assert len(targets) == 2 and sum(t["selected"] for t in targets) == 1
    chosen = next(t for t in targets if t["selected"])
    assert chosen["maxContactM"] == max(t["maxContactM"] for t in targets) == 20


def test_original_rig_site_keeps_natural_relief():
    for shape in ("flat", "rolling", "ridges"):
        s = scenario(42, shape)
        assert s["defaultRig"]["depth"] == surface_depth(s, 0, 0)
        t = s["surface"]
        depths = []
        for j in range(t["rows"]):
            north = s["bounds"]["north"][0] + j / (t["rows"] - 1) * (
                s["bounds"]["north"][1] - s["bounds"]["north"][0]
            )
            for i in range(t["columns"]):
                east = s["bounds"]["east"][0] + i / (t["columns"] - 1) * (
                    s["bounds"]["east"][1] - s["bounds"]["east"][0]
                )
                if abs(east) <= 500 * FT and abs(north) <= 300 * FT:
                    depths.append(t["depths"][j * t["columns"] + i])
        assert max(depths) - min(depths) > 0.01
        assert any(abs(d) > 0.01 for d in depths)
