"""Vector utilities and exact C1 circular fillets of freely optimized waypoints."""

from math import acos, atan2, ceil, cos, degrees, pi, sin, sqrt, tan
from ..midland import direction, minimum_curvature, in_zone

AXES = ("east", "north", "depth")


def vec(p):
    return tuple(p[k] for k in AXES)


def point(v):
    return dict(zip(AXES, v))


def add(a, b):
    return tuple(x + y for x, y in zip(a, b))


def sub(a, b):
    return tuple(x - y for x, y in zip(a, b))


def mul(a, s):
    return tuple(x * s for x in a)


def dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def norm(a):
    return sqrt(dot(a, a))


def unit(a):
    return mul(a, 1 / max(norm(a), 1e-15))


def angle(a, b):
    return acos(max(-1, min(1, dot(unit(a), unit(b)))))


def angles(v):
    return (
        degrees(atan2(sqrt(v[0] ** 2 + v[1] ** 2), v[2])),
        degrees(atan2(v[0], v[1])) % 360,
    )


def segment_distance(p, a, b):
    d = sub(b, a)
    t = max(0, min(1, dot(sub(p, a), d) / max(dot(d, d), 1e-12)))
    return norm(sub(p, add(a, mul(d, t))))


def corridor_distance(p, reference):
    return min(segment_distance(p, a, b) for a, b in zip(reference, reference[1:]))


def fillet(s, vertices, radius, step):
    """Trim polyline corners and insert arbitrary-plane circular arcs.

    Arcs are tangent to both incident segments. No template limits the number
    of turns. Every arc has curvature 1/radius; overlapping trims are rejected.
    """
    if len(vertices) < 2:
        raise ValueError("empty_reference")
    directions = [unit(sub(b, a)) for a, b in zip(vertices, vertices[1:])]
    lengths = [norm(sub(b, a)) for a, b in zip(vertices, vertices[1:])]
    trims = [0.0] * len(vertices)
    for i in range(1, len(vertices) - 1):
        theta = angle(directions[i - 1], directions[i])
        if theta > pi - 0.05:
            raise ValueError("reversing_reference")
        trims[i] = radius * tan(theta / 2)
    if any(trims[i] + trims[i + 1] > length - 1e-7 for i, length in enumerate(lengths)):
        raise ValueError("overlapping_curvature_arcs")
    inc, azi = angles(directions[0])
    if inc > 1e-7:
        raise ValueError("initial_orientation")
    stations = [
        dict(
            **point(vertices[0]),
            md=0.0,
            inclinationDeg=inc,
            azimuthDeg=azi,
            dlsDegPer100Ft=0.0,
            phase="vertical",
            inZone=False
        )
    ]

    def append(length, u, v, phase):
        if length < 1e-8:
            return
        theta = angle(u, v)
        w = unit(sub(v, mul(u, cos(theta)))) if theta > 1e-9 else u
        count = max(1, ceil(length / step))
        for j in range(1, count + 1):
            tangent = (
                add(mul(u, cos(theta * j / count)), mul(w, sin(theta * j / count)))
                if theta > 1e-9
                else u
            )
            inc, azi = angles(tangent)
            a = stations[-1]
            displacement, beta = minimum_curvature(
                length / count, a["inclinationDeg"], a["azimuthDeg"], inc, azi
            )
            p = dict(
                **point(add(vec(a), displacement)),
                md=a["md"] + length / count,
                inclinationDeg=inc,
                azimuthDeg=azi,
                dlsDegPer100Ft=degrees(beta) * 30.48 / (length / count),
                phase=phase
            )
            p["inZone"] = in_zone(s, p)
            stations.append(p)

    for i, u in enumerate(directions):
        append(
            lengths[i] - trims[i] - trims[i + 1],
            u,
            u,
            "vertical" if i == 0 else "approach",
        )
        if i + 1 < len(directions):
            append(
                radius * angle(u, directions[i + 1]),
                u,
                directions[i + 1],
                "landing" if i + 2 == len(directions) else "build",
            )
    if norm(sub(vec(stations[-1]), vertices[-1])) > 1e-5:
        raise ValueError("construction_closure")
    return stations
