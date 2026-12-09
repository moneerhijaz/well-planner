"""Full laterals, independent physical validation, material and steering costs."""

from math import ceil, cos, degrees, radians, sin
from ..midland import (
    FT,
    in_zone,
    offset,
    footprint_residual,
    direction,
    minimum_curvature,
    evaluate,
    surface_depth,
    zone_length,
)
from .geometry import (
    vec,
    point,
    add,
    sub,
    mul,
    norm,
    angle,
    dot,
    unit,
    corridor_distance,
)
from .field import allowed, prohibited, segment_prohibited


def lateral(s, heel, settings):
    tangent = direction(heel["inclinationDeg"], heel["azimuthDeg"])
    step = min(s["planner"]["sampleStepM"], 3.048)
    maximum = settings["maxLateralM"]

    def at(md):
        return point(add(vec(heel), mul(tangent, md)))

    def stop(p, prev):
        if segment_prohibited(s, vec(prev), vec(p)):
            return "prohibited_region"
        if not all(
            s["bounds"][k][0] <= p[k] <= s["bounds"][k][1]
            for k in ("east", "north", "depth")
        ):
            return "world_boundary"
        if p["depth"] < surface_depth(s, p["east"], p["north"]):
            return "terrain_clearance"
        local = p["depth"] - offset(s, p["east"], p["north"])
        if not s["reservoir"]["depth"][0] <= local <= s["reservoir"]["depth"][1]:
            return "oil_window_boundary"
        if not any(
            footprint_residual(b, p["east"], p["north"]) <= 1e-9
            for b in s["oilPatches"]
        ):
            return "reservoir_footprint_boundary"
        return None

    if not in_zone(s, heel):
        raise ValueError("landing_outside_reservoir")
    points = []
    reason = "maximum_lateral_length"
    previous = heel
    for j in range(1, ceil(maximum / step) + 1):
        distance = min(maximum, j * step)
        p = at(distance)
        hit = stop(p, previous)
        if hit:
            lo = max(0, distance - step)
            hi = distance
            for _ in range(30):
                mid = (lo + hi) / 2
                if stop(at(mid), previous):
                    hi = mid
                else:
                    lo = mid
            distance = max(0, lo - 0.001)
            reason = hit
            p = at(distance)
        if distance > (previous["md"] - heel["md"]) + 1e-7:
            p.update(
                md=heel["md"] + distance,
                inclinationDeg=heel["inclinationDeg"],
                azimuthDeg=heel["azimuthDeg"],
                dlsDegPer100Ft=0.0,
                phase="lateral",
                inZone=in_zone(s, p),
            )
            points.append(p)
            previous = p
        if hit:
            break
    if not points:
        raise ValueError("no_lateral_contact")
    return points, reason


def steering_cost(points, settings):
    cumulative = squared = 0.0
    changes = 0
    last_normal = None
    for a, b in zip(points, points[1:]):
        u = direction(a["inclinationDeg"], a["azimuthDeg"])
        v = direction(b["inclinationDeg"], b["azimuthDeg"])
        ds = b["md"] - a["md"]
        theta = radians(b["dlsDegPer100Ft"]) * ds / 30.48
        cumulative += theta
        squared += theta * theta / ds
        normal = (
            u[1] * v[2] - u[2] * v[1],
            u[2] * v[0] - u[0] * v[2],
            u[0] * v[1] - u[1] * v[0],
        )
        if norm(normal) > 1e-7:
            normal = unit(normal)
            if last_normal is not None and dot(normal, last_normal) < -0.2:
                changes += 1
            last_normal = normal
    penalty = (
        settings["curvatureWeight"] * cumulative
        + settings["tortuosityWeight"] * squared
        + settings["directionChangeWeight"] * changes
    )
    return penalty, degrees(cumulative), squared, changes


def validate(s, points, settings, heel_md, reference=None, corridor=None):
    if points[0]["inclinationDeg"] > 1e-7:
        raise ValueError("initial_orientation")
    heel = min(points, key=lambda p: abs(p["md"] - heel_md))
    if not 75 <= heel["inclinationDeg"] <= 105:
        raise ValueError("landing_orientation")
    if not in_zone(s, heel):
        raise ValueError("landing_outside_reservoir")
    maximum_deviation = 0.0
    for a, b in zip(points, points[1:]):
        ds = b["md"] - a["md"]
        if ds <= 0:
            raise ValueError("nonpositive_md")
        delta, beta = minimum_curvature(
            ds,
            a["inclinationDeg"],
            a["azimuthDeg"],
            b["inclinationDeg"],
            b["azimuthDeg"],
        )
        if degrees(beta) * 30.48 / ds > settings["maxDlsDegPer100Ft"] + 1e-6:
            raise ValueError("dogleg_limit")
        if norm(sub(add(vec(a), delta), vec(b))) > 1e-5:
            raise ValueError("survey_closure")
        # Half-station checks and a chord-error envelope for prohibited volumes.
        u = direction(a["inclinationDeg"], a["azimuthDeg"])
        v = direction(b["inclinationDeg"], b["azimuthDeg"])
        from .geometry import angles

        inc, azi = angles(add(u, v))
        half, _ = minimum_curvature(
            ds / 2, a["inclinationDeg"], a["azimuthDeg"], inc, azi
        )
        mid = add(vec(a), half)
        if segment_prohibited(s, vec(a), vec(b), ds * beta / 8 + 1e-6):
            raise ValueError("prohibited_region")
        for p in (vec(a), mid, vec(b)):
            if not allowed(s, p):
                raise ValueError("bounds_or_terrain")
            if reference and b["md"] <= heel_md + 1e-8:
                deviation = corridor_distance(p, reference)
                maximum_deviation = max(maximum_deviation, deviation)
                if deviation > corridor + 0.01:
                    raise ValueError("deviation_corridor")
    return maximum_deviation


def make_route(
    s, approach, settings, route_id, method, reference=None, corridor=None, runtime=0
):
    if method == "autonomous":
        from .drillability import validate_survey

        validate_survey(s, approach)
    heel = approach[-1]
    heel_md = heel["md"]
    tail, reason = lateral(s, heel, settings)
    points = approach + tail
    deviation = validate(s, points, settings, heel_md, reference, corridor)
    kickoff = next(
        (
            approach[i - 1]
            for i in range(1, len(approach))
            if approach[i]["inclinationDeg"] > 1e-7
        ),
        approach[0],
    )
    kop = kickoff["depth"]
    metrics, lengths = evaluate(s, points, kop, heel_md)
    if metrics["lateralInZoneM"] < 0.01:
        raise ValueError("no_contact")
    penalty, cumulative, squared, changes = steering_cost(points, settings)
    metrics.update(
        materialCostCU=metrics["costCU"],
        steeringPenaltyCU=penalty,
        costCU=metrics["costCU"] + penalty,
        cumulativeCurvatureDeg=cumulative,
        squaredCurvaturePerM=squared,
        directionChanges=changes,
        contactOfMaximumPercent=0,
        runtimeS=runtime,
        approachLengthM=heel_md,
    )
    return dict(
        id=route_id,
        categories=[],
        points=points,
        metrics=metrics,
        materialLengthsM=lengths,
        parameters=dict(
            kickoffDepth=kop,
            landingEast=heel["east"],
            detourNorth=0,
            handle=0,
            endEast=tail[-1]["east"],
            landing=point(vec(heel)),
            endpoint=point(vec(tail[-1])),
            headingDeg=heel["azimuthDeg"],
            lateralStopReason=reason,
            method=method,
            referencePath=[point(p) for p in reference] if reference else None,
            corridorM=corridor,
            maxDeviationM=deviation,
        ),
    )
