from copy import deepcopy
from math import pi, radians
import pytest
from app.models import OptimizationSettings
from app.midland import direction, minimum_curvature
from app.optimization.geometry import norm, sub, point, vec
from app.optimization.motion import Motion, connect, stations, steering_directions
from app.optimization.hybrid import search, motion_cost, spread_goals
from app.optimization.field import segment_prohibited
from test_optimization import flat_field


def config(**kw):
    return OptimizationSettings(**kw).model_dump()


def total(s, motions, settings):
    result = 0
    normal = None
    for motion in motions:
        cost, normal, reason = motion_cost(s, motion, settings, normal)
        if reason:
            return float("inf")
        result += cost
    return result


def test_exact_3d_motion_and_nonplanar_terminal_connection():
    s = flat_field()
    radius = 30.48 / radians(8)
    turn = Motion(
        (0, 0, 0), (0, 0, 1), (2**-0.5, 2**-0.5, 0), 1 / radius, pi * radius / 2
    )
    end, tangent = turn.end
    assert end == pytest.approx((radius / 2**0.5, radius / 2**0.5, radius))
    assert tangent == pytest.approx((2**-0.5, 2**-0.5, 0), abs=1e-10)
    holds = Motion(end, tangent, (0, 0, 0), 0, 100)
    samples = stations(s, [turn, holds])
    assert samples[0]["inclinationDeg"] == 0
    assert max(p["dlsDegPer100Ft"] for p in samples) == pytest.approx(8)
    assert max(b["md"] - a["md"] for a, b in zip(samples, samples[1:])) <= 3.048 + 1e-8
    for a, b in zip(samples, samples[1:]):
        displacement, _ = minimum_curvature(
            b["md"] - a["md"],
            a["inclinationDeg"],
            a["azimuthDeg"],
            b["inclinationDeg"],
            b["azimuthDeg"],
        )
        assert sub(vec(b), vec(a)) == pytest.approx(displacement, abs=1e-8)
    destination = (900, 500, 1800)
    arcs = connect((0, 0, 0), (0, 0, 1), destination, (1, 0, 0), 1 / radius)
    assert arcs[-1].end[0] == pytest.approx(destination, abs=1e-8)
    assert arcs[-1].end[1] == pytest.approx((1, 0, 0), abs=1e-8)
    assert norm(sub(arcs[0].normal, arcs[1].normal)) > 0.1
    assert arcs[0].end[1] == pytest.approx(arcs[1].tangent, abs=1e-8)
    with pytest.raises(ValueError, match="connection_dogleg"):
        connect((0, 0, 0), (0, 0, 1), (10, 0, 10), (1, 0, 0), 1 / radius)
    # The control set spans arbitrary vertical and horizontal bend planes.
    assert len(steering_directions((1, 0, 0))) == 8
    assert any(b[2] < -0.9 for b in steering_directions((1, 0, 0)))


def obstacle_field(prohibited=False):
    s = flat_field()
    c = config(maxSearchNodes=1000, maxEvaluations=40)
    goal = (900, 0, 1800)
    arcs = connect((0, 0, 0), (0, 0, 1), goal, (1, 0, 0), radians(8) / 30.48)
    center = arcs[0].at(arcs[0].length * 0.8)[0]
    body = deepcopy(s["oilPatches"][0])
    body.update(
        id="costly",
        center=point(center),
        radii=point((200, 200, 200)),
        amplitude=0,
        azimuthDeg=0,
    )
    s["costlyBeds"] = [body]
    if prohibited:
        s["prohibitedRegions"] = [
            dict(east=[-1500, 2500], north=[-150, 150], depth=[850, 950])
        ]
    return s, c, goal, arcs


def run_search(s, c, goal):
    solutions = []

    def accept(motions, goal_index, stats):
        solutions.append(motions)
        return True

    stats = search(
        s,
        point((0, 0, 0)),
        [(1, dict(**point(goal), inclinationDeg=90, azimuthDeg=90))],
        c,
        accept,
    )
    assert stats["expanded"] == c["maxSearchNodes"]
    assert stats["generated"] > stats["expanded"]
    assert solutions
    return min(solutions, key=lambda ms: total(s, ms, c)), stats


def test_motion_search_discovers_economic_avoidance():
    s, c, goal, direct = obstacle_field()
    c["maxSearchNodes"] = 600
    best, stats = run_search(s, c, goal)
    assert total(s, best, c) < total(s, direct, c) * 0.4
    assert len(best) > 2  # Discovered motion sequence, not just a direct biarc.
    cheap = deepcopy(s)
    cheap["hardRock"]["costRate"] = 1
    # The discovered route can also be shorter than a direct biarc. Isolate
    # the material-rate contribution instead of assuming a geometry ordering.
    assert total(s, direct, c) - total(cheap, direct, c) > 10000
    assert total(s, best, c) - total(cheap, best, c) < 1


def test_motion_search_leaves_direct_plane_to_avoid_prohibited_slab():
    s, c, goal, direct = obstacle_field(True)
    assert total(s, direct, c) == float("inf")
    best, stats = run_search(s, c, goal)
    assert stats["rejected"]["prohibited_region"] > 0
    survey = stations(s, best)
    from app.optimization.drillability import validate_survey

    assert validate_survey(s, survey).turn <= pi + 1e-6
    assert max(abs(p["north"]) for p in survey) > 150
    assert vec(survey[-1]) == pytest.approx(goal, abs=1e-6)
    assert direction(
        survey[-1]["inclinationDeg"], survey[-1]["azimuthDeg"]
    ) == pytest.approx((1, 0, 0), abs=1e-8)
    for a, b in zip(survey, survey[1:]):
        assert not segment_prohibited(s, vec(a), vec(b))
        _, beta = minimum_curvature(
            b["md"] - a["md"],
            a["inclinationDeg"],
            a["azimuthDeg"],
            b["inclinationDeg"],
            b["azimuthDeg"],
        )
        assert beta * 30.48 / (b["md"] - a["md"]) <= radians(8) + 1e-8


def test_motion_checks_thin_exclusion_and_reports_no_path():
    s = flat_field()
    c = config(maxSearchNodes=200)
    s["prohibitedRegions"] = [dict(east=[-1, 1], north=[-1, 1], depth=[50, 50.001])]
    cost, _, reason = motion_cost(s, Motion((0, 0, 0), (0, 0, 1), (0, 0, 0), 0, 100), c)
    assert cost == float("inf") and reason == "prohibited_region"
    s["prohibitedRegions"] = [s["bounds"]]
    found = []
    stats = search(
        s,
        point((0, 0, 0)),
        [(1, dict(east=900, north=0, depth=1800, inclinationDeg=90, azimuthDeg=90))],
        c,
        lambda *args: found.append(args),
    )
    assert not found and stats["solutions"] == 0


def test_terminal_goal_sampling_preserves_pose_diversity():
    goals = [
        (
            1,
            dict(
                east=i * 100, north=0, depth=1800, inclinationDeg=90, azimuthDeg=i * 20
            ),
        )
        for i in range(12)
    ]
    chosen = spread_goals(goals, 4)
    assert len(chosen) == 4 and chosen[0] == goals[0]
    assert max(h["east"] for _, h in chosen) >= 900


def test_search_accepts_unsampled_landing_poses():
    s = flat_field()
    s["reservoir"]["depth"] = [0, 3000]
    s["oilPatches"][0].update(
        center=point((0, 0, 1500)), radii=point((2200, 2200, 1500)), amplitude=0
    )
    found = []

    def accept(motions, goal_index, stats):
        found.append((goal_index, motions[-1].end))
        return True

    # A shallow guide isolates landing discovery from long-approach exploration.
    goal = (900, 0, 500)
    stats = search(
        s,
        point((0, 0, 0)),
        [(1, dict(**point(goal), inclinationDeg=90, azimuthDeg=90))],
        # Less greedy guidance explores early detours before reaching landings.
        config(maxSearchNodes=1000),
        accept,
    )
    assert stats["freeLandings"] > 0
    assert any(index == -1 and norm(sub(end[0], goal)) > 100 for index, end in found)
