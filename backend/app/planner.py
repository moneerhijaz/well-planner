from collections import Counter
from itertools import product
from math import isfinite
from .geometry import build_path, resample, max_dls
from .metrics import integrate
from .scenario import inside


def valid_geometry(points, start, scenario):
    return (
        points[0] == start
        and inside(points[-1], scenario["reservoir"])
        and all(
            all(isfinite(x) for x in p) and inside(p, scenario["bounds"])
            for p in points
        )
        and all(b[2] >= a[2] - 1e-8 for a, b in zip(points, points[1:]))
    )


def choose_alternatives(candidates):
    if not candidates:
        return [], {}
    r = lambda x: round(x, 6)
    keys = {
        "shortest": lambda c: (
            r(c["metrics"]["lengthM"]),
            r(c["metrics"]["costCU"]),
            c["id"],
        ),
        "lowestCost": lambda c: (
            r(c["metrics"]["costCU"]),
            r(c["metrics"]["lengthM"]),
            c["id"],
        ),
        "maxContact": lambda c: (
            -r(c["metrics"]["reservoirContactM"]),
            r(c["metrics"]["costCU"]),
            c["id"],
        ),
    }
    winners = {name: min(candidates, key=key)["id"] for name, key in keys.items()}
    unique = list(dict.fromkeys(winners.values()))
    by_id = {c["id"]: c for c in candidates}
    return [
        dict(by_id[id], categories=[k for k, v in winners.items() if v == id])
        for id in unique
    ], winners


def plan(scenario, rig):
    if scenario.get("structure"):
        from .midland import plan_midland

        return plan_midland(scenario, rig)
    if scenario.get("terrain"):
        from .terrain_planner import plan_terrain

        return plan_terrain(scenario, rig)
    start = (rig["east"], rig["north"], rig["depth"])
    if (
        not all(isfinite(x) for x in start)
        or start[2] != 0
        or not all(
            scenario["rigPad"][axis][0] <= rig[axis] <= scenario["rigPad"][axis][1]
            for axis in ("east", "north")
        )
    ):
        raise ValueError("Rig must lie on the permitted surface pad")
    feasible, rejected = [], Counter()
    count = 0
    for k, l, b, h, e in product(
        (250, 400, 550), (1450, 1750, 2000), (-450, 0, 450), (300, 500), (2050, 2180)
    ):
        count += 1
        if e <= l or k + h > 1425 or l - h < start[0]:
            rejected["parameter_constraints"] += 1
            continue
        dense = build_path(start, k, l, b, h, e)
        stations = resample(dense, scenario["planner"]["sampleStepM"])
        if not valid_geometry(dense, start, scenario) or not valid_geometry(
            [p for p, _ in stations], start, scenario
        ):
            rejected["bounds_or_depth"] += 1
            continue
        metrics, materials = integrate(dense, scenario)
        metrics["maxDlsDegPer30M"] = max_dls([p for p, _ in stations])
        if metrics["reservoirContactM"] < scenario["planner"]["minContactM"]:
            rejected["insufficient_contact"] += 1
            continue
        if metrics["maxDlsDegPer30M"] > scenario["planner"]["demoMaxDlsDegPer30M"]:
            rejected["demo_curvature"] += 1
            continue
        feasible.append(
            {
                "id": f"k{k}-l{l}-b{b}-h{h}-e{e}",
                "parameters": dict(
                    kickoffDepth=k, landingEast=l, detourNorth=b, handle=h, endEast=e
                ),
                "points": [
                    dict(east=p[0], north=p[1], depth=p[2], md=md) for p, md in stations
                ],
                "metrics": metrics,
                "materialLengthsM": materials,
            }
        )
    alternatives, winners = choose_alternatives(feasible)
    return dict(
        scenarioId=scenario["id"],
        units="m",
        rig=rig,
        alternatives=alternatives,
        winners=winners,
        diagnostics=dict(
            candidateCount=count,
            feasibleCount=len(feasible),
            rejectedByReason=dict(rejected),
        ),
        warnings=[
            "Synthetic model; not for operational well planning.",
            "Best means best within the sampled family. Endpoints differ within R1.",
            "Cost is synthetic CU; reservoir contact is a geometric proxy, not a production forecast.",
        ],
    )
