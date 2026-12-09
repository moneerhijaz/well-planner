"""Conservative geometric planning envelope, not a BHA/torque-drag model.

These policy limits are application assumptions, not universal drilling limits.
DLS remains user-configured. Limit winding in addition to local curvature; allow
up-dip travel only within the reservoir. Ignore azimuth at the vertical pole.
"""

from dataclasses import dataclass
from math import atan2, ceil, radians
from ..midland import in_zone, direction
from .geometry import angle, point, unit, norm
from .motion import cross


@dataclass(frozen=True)
class Steering:
    turn: float = 0.0
    heading_travel: float = 0.0
    plane_travel: float = 0.0
    heading: float | None = None
    normal: tuple | None = None


def advance(state, incoming, outgoing, position, s, turn=None):
    turn = angle(incoming, outgoing) if turn is None else turn
    total = state.turn + turn
    if total > radians(180) + 1e-6:
        raise ValueError("total_turn_limit")
    if outgoing[2] < -1e-7 and (
        outgoing[2] < -0.2588190451 - 1e-7 or not in_zone(s, point(position))
    ):
        raise ValueError("upward_approach")
    heading = state.heading
    travel = state.heading_travel
    # Azimuth is undefined at vertical; do not count pole noise as steering.
    if outgoing[2] < 0.984807753:  # inclination >= 10 degrees
        current = atan2(outgoing[0], outgoing[1])
        if heading is not None:
            travel += abs(
                (current - heading + radians(180)) % radians(360) - radians(180)
            )
        heading = current
    if travel > radians(180) + 1e-6:
        raise ValueError("heading_winding_limit")
    normal = cross(incoming, outgoing)
    plane_travel = state.plane_travel
    previous = state.normal
    if norm(normal) > 1e-7:
        normal = unit(normal)
        if previous is not None:
            plane_travel += angle(previous, normal)
        previous = normal
    if plane_travel > radians(360) + 1e-5:
        raise ValueError("steering_plane_limit")
    return Steering(total, travel, plane_travel, heading, previous)


def extend(s, state, motion):
    if state.turn + motion.curvature * motion.length > radians(180) + 1e-6:
        raise ValueError("total_turn_limit")
    # A meaningful steering command persists for at least one 100-ft interval.
    # Tiny terminal corrections (<1 degree) are exempt.
    if motion.length < 30.48 - 1e-6 and motion.curvature * motion.length > radians(1):
        raise ValueError("short_steering_section")
    count = max(
        1, ceil(motion.length / 15), ceil(motion.curvature * motion.length / radians(2))
    )
    incoming = motion.tangent
    for i in range(1, count + 1):
        p, outgoing = motion.at(motion.length * i / count)
        state = advance(
            state, incoming, outgoing, p, s, motion.curvature * motion.length / count
        )
        incoming = outgoing
    return state


def validate_survey(s, points):
    """Independent whole-route check of winding and inclination at fine stations."""
    state = Steering()
    for a, b in zip(points, points[1:]):
        state = advance(
            state,
            direction(a["inclinationDeg"], a["azimuthDeg"]),
            direction(b["inclinationDeg"], b["azimuthDeg"]),
            tuple(b[k] for k in ("east", "north", "depth")),
            s,
        )
    return state
