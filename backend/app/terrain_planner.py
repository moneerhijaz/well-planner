"""Heading-adaptive trajectory search from any point on the generated surface."""

from collections import Counter
from itertools import product
from math import atan2, cos, sin, pi, dist
from .geometry import resample, max_dls
from .metrics import integrate
from .terrain import surface_depth, reservoir_contains, horizon_depth
from .scenario import inside
from .audit import calculations


def curve(start, kickoff, landing, direction, handle, detour, end):
    p0 = (start[0], start[1], kickoff)
    p1 = (start[0], start[1], kickoff + handle)
    p2 = (
        landing[0] - handle * direction[0],
        landing[1] - handle * direction[1],
        landing[2],
    )
    controls = (p0, p1, p2, landing)
    points = [start]
    for i in range(301):
        t = i / 300
        weights = ((1 - t) ** 3, 3 * (1 - t) ** 2 * t, 3 * (1 - t) * t * t, t**3)
        p = [sum(w * c[j] for w, c in zip(weights, controls)) for j in range(3)]
        bump = detour * sin(pi * t) ** 2
        p[0] += -direction[1] * bump
        p[1] += direction[0] * bump
        points.append(tuple(p))
    points.append(end)
    return points, controls


def plan_terrain(scenario, rig):
    from .planner import choose_alternatives

    start = (rig["east"], rig["north"], rig["depth"])
    expected = surface_depth(scenario, *start[:2])
    if (
        not all(
            scenario["bounds"][axis][0] <= rig[axis] <= scenario["bounds"][axis][1]
            for axis in ("east", "north")
        )
        or abs(start[2] - expected) > 0.01
    ):
        raise ValueError(
            "Rig must be on the terrain surface within E 0–2400 m and N 0–1600 m"
        )
    body = scenario["terrain"]["reservoirBody"]
    center = body["center"]
    # Direction follows the rig-to-reservoir bearing; multiple rotations permit a build even directly above the target.
    bearing = atan2(center["north"] - start[1], center["east"] - start[0])
    feasible = []
    rejected = Counter()
    traces = []
    geometry = {}
    for index, (kop, angle, landing_offset, detour, handle, end_offset) in enumerate(
        product(
            (180, 330),
            (0, -pi / 2, pi / 2, pi),
            (-0.65, -0.15),
            (-320, 0, 320),
            (350, 550),
            (0.35, 0.75),
        )
    ):
        direction = (cos(bearing + angle), sin(bearing + angle))
        radius = (
            1
            / (
                (direction[0] / body["radii"]["east"]) ** 2
                + (direction[1] / body["radii"]["north"]) ** 2
            )
            ** 0.5
        )
        landing = (
            center["east"] + direction[0] * radius * landing_offset,
            center["north"] + direction[1] * radius * landing_offset,
            center["depth"],
        )
        end = (
            center["east"] + direction[0] * radius * end_offset,
            center["north"] + direction[1] * radius * end_offset,
            center["depth"],
        )
        kickoff = start[2] + kop
        id = f"t{index:03d}-k{kop}-h{handle}-b{detour}"
        checks = []
        record = {
            "id": id,
            "checks": checks,
            "metrics": None,
            "rank": {},
            "parameters": {
                "kickoffOffset": kop,
                "rotationDeg": angle * 180 / pi,
                "landingOffset": landing_offset,
                "detour": detour,
                "handle": handle,
                "endOffset": end_offset,
            },
        }
        traces.append(record)

        def check(name, passed, observed, limit):
            checks.append(
                {"name": name, "passed": passed, "observed": observed, "limit": limit}
            )
            if not passed:
                rejected[name] += 1
            return passed

        if not check(
            "parameter_constraints",
            kickoff + handle <= landing[2],
            kickoff + handle,
            landing[2],
        ):
            continue
        dense, controls = curve(start, kickoff, landing, direction, handle, detour, end)
        stations = resample(dense, scenario["planner"]["sampleStepM"])
        all_points = dense + [p for p, _ in stations]
        outside = sum(
            not inside(p, scenario["bounds"])
            or p[2] < surface_depth(scenario, p[0], p[1]) - 1e-6
            or p[2] > horizon_depth(scenario, 3, p[0], p[1]) + 1e-6
            for p in all_points
        )
        if not check("bounds", outside == 0, outside, 0):
            continue
        upward = sum(b[2] < a[2] - 1e-8 for a, b in zip(dense, dense[1:]))
        if not check("monotone_depth", upward == 0, upward, 0):
            continue
        if not check(
            "endpoint_in_reservoir",
            reservoir_contains(end, scenario),
            1 if reservoir_contains(end, scenario) else 0,
            1,
        ):
            continue
        metrics, materials = integrate(dense, scenario)
        metrics["maxDlsDegPer30M"] = max_dls([p for p, _ in stations])
        record["metrics"] = metrics
        if not check(
            "minimum_contact",
            metrics["reservoirContactM"] >= scenario["planner"]["minContactM"],
            metrics["reservoirContactM"],
            scenario["planner"]["minContactM"],
        ):
            continue
        if not check(
            "demo_curvature",
            metrics["maxDlsDegPer30M"] <= scenario["planner"]["demoMaxDlsDegPer30M"],
            metrics["maxDlsDegPer30M"],
            scenario["planner"]["demoMaxDlsDegPer30M"],
        ):
            continue
        params = {
            "kickoffDepth": kickoff,
            "landingEast": landing[0],
            "detourNorth": detour,
            "handle": handle,
            "endEast": end[0],
            "landing": dict(zip(("east", "north", "depth"), landing)),
            "endpoint": dict(zip(("east", "north", "depth"), end)),
            "controlPoints": [
                dict(zip(("east", "north", "depth"), p)) for p in controls
            ],
            "headingDeg": (90 - (bearing + angle) * 180 / pi) % 360,
        }
        candidate = {
            "id": id,
            "parameters": params,
            "points": [
                dict(east=p[0], north=p[1], depth=p[2], md=md) for p, md in stations
            ],
            "metrics": metrics,
            "materialLengthsM": materials,
        }
        feasible.append(candidate)
        geometry[id] = (dense, stations)
    alternatives, winners = choose_alternatives(feasible)
    orderings = {
        "shortest": lambda r: (
            round(r["metrics"]["lengthM"], 6),
            round(r["metrics"]["costCU"], 6),
            r["id"],
        ),
        "lowestCost": lambda r: (
            round(r["metrics"]["costCU"], 6),
            round(r["metrics"]["lengthM"], 6),
            r["id"],
        ),
        "maxContact": lambda r: (
            -round(r["metrics"]["reservoirContactM"], 6),
            round(r["metrics"]["costCU"], 6),
            r["id"],
        ),
    }
    by_id = {r["id"]: r for r in traces}
    for objective, key in orderings.items():
        for rank, candidate in enumerate(sorted(feasible, key=key), 1):
            by_id[candidate["id"]]["rank"][objective] = rank
    for alternative in alternatives:
        dense, stations = geometry[alternative["id"]]
        alternative["calculations"] = calculations(dense, stations, scenario)
    return {
        "scenarioId": scenario["id"],
        "units": "m",
        "rig": rig,
        "alternatives": alternatives,
        "winners": winners,
        "diagnostics": {
            "candidateCount": len(traces),
            "feasibleCount": len(feasible),
            "rejectedByReason": dict(rejected),
        },
        "audit": {
            "candidates": traces,
            "rules": [
                "Enumerate kickoff × bearing rotation × landing offset × detour × handle × endpoint offset.",
                "Stop evaluating a candidate at the first failed constraint; later checks are not run.",
                "Integrate each dense chord with midpoint subsegments no longer than 5 m.",
                "Hard bodies override the host material rate; reservoir contact is tracked independently.",
                "Resample at 5 m cumulative MD; measure adjacent chord angles in degrees per 30 m.",
                "Rank all feasible candidates. Objective and secondary metrics round to 1e-6; final tie-break is stable ID.",
            ],
        },
        "warnings": [
            "Synthetic geology and difficulty rates; not for operational well planning."
        ],
    }
