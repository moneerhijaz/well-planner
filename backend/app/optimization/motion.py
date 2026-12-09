"""Exact 3D drilling motions: straight holds and arbitrary-plane circular arcs.

Search poses stay continuous. Discretization belongs to search bookkeeping,
never to the physical path. Each motion preserves its incoming tangent.
"""

from dataclasses import dataclass
from math import atan2, ceil, cos, degrees, pi, sin, sqrt
from ..midland import in_zone
from .geometry import add, sub, mul, dot, norm, unit, angles, point


def cross(a, b):
    return (
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    )


@dataclass(frozen=True)
class Motion:
    origin: tuple
    tangent: tuple
    bend: tuple  # unit normal to tangent, pointing toward center; zero for straight
    curvature: float
    length: float

    def at(self, distance):
        if self.curvature < 1e-12:
            return add(self.origin, mul(self.tangent, distance)), self.tangent
        theta = distance * self.curvature
        displacement = add(
            mul(self.tangent, sin(theta) / self.curvature),
            mul(self.bend, (1 - cos(theta)) / self.curvature),
        )
        tangent = add(mul(self.tangent, cos(theta)), mul(self.bend, sin(theta)))
        return add(self.origin, displacement), tangent

    @property
    def end(self):
        return self.at(self.length)

    @property
    def normal(self):
        return cross(self.tangent, self.bend) if self.curvature > 1e-12 else None


def arc_to(origin, tangent, destination):
    """Unique forward minor circular arc matching a start tangent and endpoint."""
    chord = sub(destination, origin)
    parallel = dot(chord, tangent)
    perpendicular = sub(chord, mul(tangent, parallel))
    height = norm(perpendicular)
    if norm(chord) < 1e-8:
        return None
    if height < 1e-8:
        if parallel <= 0:
            raise ValueError("backward_connection")
        return Motion(origin, tangent, (0, 0, 0), 0, parallel)
    theta = 2 * atan2(height, parallel)
    if theta > pi + 1e-8:
        raise ValueError("looping_connection")
    curvature = 2 * height / dot(chord, chord)
    return Motion(origin, tangent, unit(perpendicular), curvature, theta / curvature)


def connect(origin, incoming, goal, outgoing, max_curvature):
    """Balanced spatial biarc, used only as a feasible terminal expansion.

    Two tangent arcs connect full 3D poses, without snapping or post-smoothing.
    The rest of the search path may contain any number of independently chosen
    arcs. Reject connections that cannot meet the hard curvature limit.
    """
    v = sub(goal, origin)
    if norm(v) < 1e-7:
        if norm(sub(incoming, outgoing)) < 1e-7:
            return []
        raise ValueError("coincident_orientation")
    a = 2 * (1 - dot(incoming, outgoing))
    b = 2 * dot(v, add(incoming, outgoing))
    vv = dot(v, v)
    if abs(a) < 1e-10:
        if b <= 1e-10:
            raise ValueError("backward_connection")
        d = vv / b
    else:
        # Stable positive quadratic root.
        root = sqrt(b * b + 4 * a * vv)
        d = 2 * vv / (root + b) if b >= 0 else (root - b) / (2 * a)
    middle = mul(add(add(origin, goal), mul(sub(incoming, outgoing), d)), 0.5)
    first = arc_to(origin, incoming, middle)
    backward = arc_to(goal, mul(outgoing, -1), middle)
    motions = [first] if first else []
    if backward:
        _, reverse_tangent = backward.end
        if backward.curvature > 1e-12:
            center = add(backward.origin, mul(backward.bend, 1 / backward.curvature))
            bend = unit(sub(center, middle))
        else:
            bend = (0, 0, 0)
        motions.append(
            Motion(
                middle,
                mul(reverse_tangent, -1),
                bend,
                backward.curvature,
                backward.length,
            )
        )
    if any(m.curvature > max_curvature + 1e-10 for m in motions):
        raise ValueError("connection_dogleg")
    if len(motions) == 2 and norm(sub(motions[0].end[1], motions[1].tangent)) > 1e-6:
        raise ValueError("connection_tangent")
    if motions and (
        norm(sub(motions[-1].end[0], goal)) > 1e-5
        or norm(sub(motions[-1].end[1], outgoing)) > 1e-6
    ):
        raise ValueError("connection_closure")
    return motions


def steering_directions(tangent):
    anchor = (0, 0, 1) if abs(tangent[2]) < 0.9 else (1, 0, 0)
    u = unit(cross(tangent, anchor))
    v = cross(tangent, u)
    return [add(mul(u, cos(i * pi / 4)), mul(v, sin(i * pi / 4))) for i in range(8)]


def stations(s, motions, step=3.048):
    if not motions:
        raise ValueError("empty_motion_path")
    inc, azi = angles(motions[0].tangent)
    result = [
        dict(
            **point(motions[0].origin),
            md=0.0,
            inclinationDeg=inc,
            azimuthDeg=azi,
            dlsDegPer100Ft=0.0,
            phase="vertical",
            inZone=False
        )
    ]
    for motion in motions:
        if (
            norm(
                sub(
                    motion.origin,
                    tuple(result[-1][k] for k in ("east", "north", "depth")),
                )
            )
            > 1e-5
        ):
            raise ValueError("motion_position_gap")
        previous = result[-1]
        from ..midland import direction

        if (
            norm(
                sub(
                    motion.tangent,
                    direction(previous["inclinationDeg"], previous["azimuthDeg"]),
                )
            )
            > 1e-6
        ):
            raise ValueError("motion_tangent_gap")
        count = max(1, ceil(motion.length / step))
        md = result[-1]["md"]
        phase = (
            "build"
            if motion.curvature > 1e-12
            else ("vertical" if motion.tangent[2] > 0.999999 else "approach")
        )
        for j in range(1, count + 1):
            distance = motion.length * j / count
            p, t = motion.at(distance)
            inc, azi = angles(t)
            station = dict(
                **point(p),
                md=md + distance,
                inclinationDeg=inc,
                azimuthDeg=azi,
                dlsDegPer100Ft=degrees(motion.curvature) * 30.48,
                phase=phase
            )
            station["inZone"] = in_zone(s, station)
            result.append(station)
    return result
