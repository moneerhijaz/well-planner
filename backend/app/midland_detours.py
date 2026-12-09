"""Rock-specific, curvature-limited detours compared on identical target scope."""

from math import ceil, cos, sin, radians, degrees, pi
from .midland import FT, minimum_curvature, offset, bed_contains, in_zone, evaluate


def crossed_hold_beds(s, route):
    points = route["points"]
    hold = [(a, b) for a, b in zip(points, points[1:]) if b["phase"] == "hold"]
    if not hold:
        return []
    start, end = hold[0][0]["md"], hold[-1][1]["md"]
    result = []
    for body in s["costlyBeds"]:
        crossed = [
            b["md"]
            for a, b in hold
            if bed_contains(
                body,
                b["east"],
                b["north"],
                b["depth"] - offset(s, b["east"], b["north"]),
            )
        ]
        if crossed:
            # Local steering window spans the crossed body plus room to turn.
            low = max(start, min(crossed) - 450)
            high = min(end, max(crossed) + 450)
            if high - low > 200:
                result.append(
                    (
                        body["id"],
                        (low - start) / (end - start),
                        (high - start) / (end - start),
                    )
                )
    return result


def detour_profile(s, route, window, amplitude):
    original = route["points"]
    sections = []
    for a, b in zip(original, original[1:]):
        if not sections or sections[-1]["phase"] != b["phase"]:
            sections.append(
                dict(
                    phase=b["phase"],
                    length=0.0,
                    inc0=a["inclinationDeg"],
                    inc1=b["inclinationDeg"],
                )
            )
        sections[-1]["length"] += b["md"] - a["md"]
        sections[-1]["inc1"] = b["inclinationDeg"]
    if [x["phase"] for x in sections] != [
        "vertical",
        "build",
        "hold",
        "build",
        "lateral",
    ]:
        return None
    base = original[0]["azimuthDeg"]
    inc = sections[2]["inc0"]
    hold_length = sections[2]["length"]
    lo, hi = window

    def azimuth(t):
        return (
            (base + amplitude * sin(2 * pi * (t - lo) / (hi - lo))) % 360
            if lo < t < hi
            else base
        )

    count = max(
        2,
        ceil(
            hold_length
            / (max(0.35, cos(radians(amplitude))) * s["planner"]["sampleStepM"])
        ),
    )
    # Integrate a unit-MD hold. Scale it to retain the original forward departure.
    unit = [0.0, 0.0, 0.0]
    for j in range(1, count + 1):
        delta, _ = minimum_curvature(
            1 / count, inc, azimuth((j - 1) / count), inc, azimuth(j / count)
        )
        unit = [x + y for x, y in zip(unit, delta)]
    forward = unit[0] * sin(radians(base)) + unit[1] * cos(radians(base))
    if forward <= 0:
        return None
    length = hold_length * sin(radians(inc)) / forward
    extra_vertical = length * unit[2] - hold_length * cos(radians(inc))
    kickoff = sections[0]["length"] - extra_vertical
    if kickoff < 30:
        return None
    sections[0]["length"] = kickoff
    sections[2]["length"] = length
    points = [dict(original[0])]
    for section in sections:
        hold = section["phase"] == "hold"
        n = (
            count
            if hold
            else max(1, ceil(section["length"] / s["planner"]["sampleStepM"]))
        )
        for j in range(1, n + 1):
            previous = points[-1]
            inclination = section["inc0"] + (section["inc1"] - section["inc0"]) * j / n
            azi = azimuth(j / n) if hold else base
            ds = section["length"] / n
            delta, beta = minimum_curvature(
                ds, previous["inclinationDeg"], previous["azimuthDeg"], inclination, azi
            )
            p = {k: previous[k] + d for k, d in zip(("east", "north", "depth"), delta)}
            p.update(
                md=previous["md"] + ds,
                inclinationDeg=inclination,
                azimuthDeg=azi,
                dlsDegPer100Ft=degrees(beta) * 30.48 / ds,
                phase=section["phase"],
            )
            p["inZone"] = in_zone(s, p)
            points.append(p)
    heel = sum(x["length"] for x in sections[:-1])
    return points, original[0]["depth"] + kickoff, heel


def shortened_scope(s, route, lateral_length):
    """Keep the same approach; stop the lateral at a different required scope."""
    stop = route["metrics"]["heelMdM"] + lateral_length
    points = []
    for p in route["points"]:
        if p["md"] <= stop + 1e-9:
            points.append(dict(p))
        else:
            a = points[-1]
            ds = stop - a["md"]
            if ds > 1e-8:
                fraction = ds / (p["md"] - a["md"])
                inc = (
                    a["inclinationDeg"]
                    + (p["inclinationDeg"] - a["inclinationDeg"]) * fraction
                )
                azi = (
                    a["azimuthDeg"]
                    + ((p["azimuthDeg"] - a["azimuthDeg"] + 180) % 360 - 180) * fraction
                )
                delta, beta = minimum_curvature(
                    ds, a["inclinationDeg"], a["azimuthDeg"], inc, azi
                )
                end = dict(
                    p,
                    **{k: a[k] + d for k, d in zip(("east", "north", "depth"), delta)},
                )
                end.update(
                    md=stop,
                    inclinationDeg=inc,
                    azimuthDeg=azi,
                    dlsDegPer100Ft=degrees(beta) * 30.48 / ds,
                )
                end["inZone"] = in_zone(s, end)
                points.append(end)
            break
    metrics, lengths = evaluate(
        s, points, route["metrics"]["kopM"], route["metrics"]["heelMdM"]
    )
    return dict(
        route,
        id=f'{route["id"]}-scope-{lateral_length:.3f}',
        points=points,
        metrics=metrics,
        materialLengthsM=lengths,
        parameters=dict(
            route["parameters"],
            endpoint={k: points[-1][k] for k in ("east", "north", "depth")},
            endEast=points[-1]["east"],
        ),
    )
