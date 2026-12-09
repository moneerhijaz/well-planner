"""Explicit calculation records, never inferred explanations."""

from math import dist, acos, degrees, sqrt
from .geometry import subsegments
from .scenario import material
from .terrain import reservoir_contains


def calculations(dense, stations, scenario):
    records = []
    cumulative = cost = contact = 0.0
    for index, (p, ds) in enumerate(
        subsegments(dense, scenario["planner"]["sampleStepM"])
    ):
        name, rate = material(p, scenario)
        hit = reservoir_contains(p, scenario)
        cumulative += ds
        cost += ds * rate
        contact += ds if hit else 0
        records.append(
            {
                "index": index,
                "east": p[0],
                "north": p[1],
                "depth": p[2],
                "ds": ds,
                "md": cumulative,
                "material": name,
                "rate": rate,
                "cost": ds * rate,
                "cumulativeCost": cost,
                "contact": ds if hit else 0,
                "cumulativeContact": contact,
            }
        )
    curvature = []
    for index, ((a, ma), (b, mb), (c, mc)) in enumerate(
        zip(stations, stations[1:], stations[2:])
    ):
        u = tuple(y - x for x, y in zip(a, b))
        v = tuple(y - x for x, y in zip(b, c))
        nu, nv = dist(a, b), dist(b, c)
        if min(nu, nv) < 1e-9:
            continue
        angle = degrees(
            acos(max(-1, min(1, sum(x * y for x, y in zip(u, v)) / (nu * nv))))
        )
        curvature.append(
            {
                "station": index + 1,
                "md": mb,
                "incomingLength": nu,
                "outgoingLength": nv,
                "angleDeg": angle,
                "dls": angle * 30 / ((nu + nv) / 2),
            }
        )
    return {"integration": records, "curvature": curvature}
