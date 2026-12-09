from collections import defaultdict
from copy import deepcopy
from math import cos, radians, sin
import pytest
from app.midland import plan_midland, direction
from app.models import OptimizationSettings
from app.optimization.entries import targets
from app.optimization.hybrid import spread_goals
from app.optimization.geometry import point, vec, sub, norm, dot
from test_optimization import flat_field


def symmetric_world():
    s = flat_field()
    s["bounds"] = {"east": [-3000, 3000], "north": [-3000, 3000], "depth": [0, 3000]}
    s["reservoir"]["depth"] = [1790, 1810]
    s["oilPatches"] = s["oilPatches"][:1]
    s["oilPatches"][0].update(
        center=point((0, 0, 1800)),
        radii=point((600, 1000, 10)),
        amplitude=0,
        azimuthDeg=0,
        outlineSegments=0,
    )
    return s


@pytest.fixture(scope="module")
def paired():
    s = symmetric_world()
    settings = OptimizationSettings(
        maxEvaluations=32, maxSearchNodes=200, maxRuntimeS=60
    ).model_dump()
    rigs = [point((0, -1600, 0)), point((0, 1600, 0))]
    return s, settings, rigs, [targets(s, settings, rig) for rig in rigs]


def test_all_crossings_have_opposite_entries_and_symmetric_headings(paired):
    s, settings, rigs, all_goals = paired
    for goals in all_goals:
        pairs = defaultdict(list)
        for length, h in goals:
            pairs[h["_entryPair"]].append((length, h))
        assert pairs and all(len(pair) == 2 for pair in pairs.values())
        for pair in pairs.values():
            (la, a), (lb, b) = pair
            assert abs((a["azimuthDeg"] - b["azimuthDeg"]) % 360 - 180) < 1e-7
            assert (
                dot(
                    sub(vec(b), vec(a)), direction(a["inclinationDeg"], a["azimuthDeg"])
                )
                > 0
            )
            assert (
                dot(
                    sub(vec(a), vec(b)), direction(b["inclinationDeg"], b["azimuthDeg"])
                )
                > 0
            )
            assert la == pytest.approx(lb, abs=1e-5)
        headings = {round(h["azimuthDeg"], 5) for _, h in goals}
        for heading in headings:
            assert round((heading + 180) % 360, 5) in headings
            assert round((-heading) % 360, 5) in headings


def test_diversity_filter_keeps_near_side_and_its_partner_for_mirrored_rigs(paired):
    s, settings, rigs, all_goals = paired
    for rig, goals in zip(rigs, all_goals):
        chosen = spread_goals(goals, 24, settings["contactFraction"])
        assert len(chosen) == 24
        assert chosen[0][1]["_rigDistance"] == pytest.approx(
            min(h["_rigDistance"] for _, h in goals)
        )
        assert chosen[0][1]["north"] * rig["north"] > 0
        grouped = defaultdict(list)
        for _, h in chosen:
            grouped[h["_entryPair"]].append(h)
        assert all(len(pair) == 2 for pair in grouped.values())
        assert max(length for length, _ in chosen) == max(length for length, _ in goals)
        floor = settings["contactFraction"] * max(length for length, _ in goals)
        cheapest = min(
            (h["_entryCost"] for length, h in goals if length + 0.1 >= floor)
        )
        assert min(
            h["_entryCost"] for length, h in chosen if length + 0.1 >= floor
        ) == pytest.approx(cheapest)


def test_rig_bearing_adds_symmetric_crossings(paired):
    s, settings, _, _ = paired
    rig = point((-1300, -1100, 0))
    goals = targets(s, settings, rig)
    from math import atan2, degrees

    bearing = degrees(atan2(-rig["east"], -rig["north"]))
    headings = [h["azimuthDeg"] for _, h in goals]
    for offset in (-30, -15, 0, 15, 30):
        for reverse in (0, 180):
            desired = (bearing + offset + reverse) % 360
            assert any(abs((a - desired + 180) % 360 - 180) < 1e-6 for a in headings)


def test_complete_well_selection_prefers_near_entry_in_mirrored_uniform_geology(paired):
    s, settings, rigs, _ = paired
    costs = []
    for rig in rigs:
        result = plan_midland(s, rig, settings=settings)
        winner = next(
            r
            for r in result["alternatives"]
            if r["id"] == result["winners"]["lowestCost"]
        )
        landing = winner["parameters"]["landing"]
        assert landing["north"] * rig["north"] > 0
        assert (
            winner["metrics"]["reservoirContactM"] + 0.1
            >= result["optimization"]["requiredContactM"]
        )
        costs.append(winner["metrics"]["costCU"])
    assert costs[0] == pytest.approx(costs[1], rel=0.01)
