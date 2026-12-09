"""Drillable material costs are soft costs; prohibited boxes are hard exclusions."""

from math import ceil
from ..midland import material_at, surface_depth
from .geometry import AXES, add, sub, mul, norm, point


def prohibited(s, p):
    return any(
        all(box[k][0] <= p[k] <= box[k][1] for k in AXES)
        for box in s.get("prohibitedRegions", [])
    )


def segment_prohibited(s, a, b, margin=0):
    for box in s.get("prohibitedRegions", []):
        lo, hi = 0.0, 1.0
        for i, k in enumerate(AXES):
            d = b[i] - a[i]
            if abs(d) < 1e-12:
                if not box[k][0] - margin <= a[i] <= box[k][1] + margin:
                    hi = -1
                    break
            else:
                u = (box[k][0] - margin - a[i]) / d
                v = (box[k][1] + margin - a[i]) / d
                lo = max(lo, min(u, v))
                hi = min(hi, max(u, v))
        if lo <= hi:
            return True
    return False


def allowed(s, v):
    p = point(v)
    return (
        all(s["bounds"][k][0] <= p[k] <= s["bounds"][k][1] for k in AXES)
        and p["depth"] >= surface_depth(s, p["east"], p["north"]) - 0.005
        and not prohibited(s, p)
    )


def edge_cost(s, a, b, step=35):
    if segment_prohibited(s, a, b):
        return float("inf")
    length = norm(sub(b, a))
    count = max(1, ceil(length / step))
    total = 0.0
    for j in range(count + 1):
        v = add(a, mul(sub(b, a), j / count))
        if not allowed(s, v):
            return float("inf")
        rate = material_at(s, point(v))[1]
        total += rate * (0.5 if j in (0, count) else 1)
    return total / count * length
