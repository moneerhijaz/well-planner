"""Symmetric reservoir crossings and rig-relative entry-guide priorities."""

from math import atan2, cos, degrees, radians, sin
from ..midland import direction, footprint_residual, offset
from .geometry import vec, sub, norm
from .field import edge_cost
from .motion import connect
from .drillability import Steering, extend
from .hybrid import motion_cost
from .trajectory import lateral


def targets(s, settings, rig, checkpoint=lambda: None):
    choices = []
    for body in s["oilPatches"]:
        center = body["center"]
        bearing = degrees(
            atan2(center["east"] - rig["east"], center["north"] - rig["north"])
        )
        # Unoriented axes: every crossing below is evaluated in BOTH directions.
        axes = []
        for base in (-body["azimuthDeg"], bearing):
            for turn in (0, -15, 15, -30, 30, -60, 60, 90):
                axis = (base + turn) % 180
                if not any(
                    abs((axis - other + 90) % 180 - 90) < 1e-6 for other in axes
                ):
                    axes.append(axis)
        for axis in axes:
            checkpoint()
            de, dn = sin(radians(axis)), cos(radians(axis))
            extent = 2 * max(body["radii"]["east"], body["radii"]["north"])
            for side in (0, -0.3, 0.3):
                e = center["east"] + side * body["radii"]["east"] * dn
                n = center["north"] - side * body["radii"]["east"] * de
                if footprint_residual(body, e, n) > 0:
                    continue
                endpoints = []
                for end in (-1, 1):
                    # The first exit from the inside anchor defines this same
                    # contiguous crossing, including irregular polygon notches.
                    lo = 0.0
                    for j in range(1, 65):
                        hi = extent * j / 64
                        if (
                            footprint_residual(
                                body, e + end * de * hi, n + end * dn * hi
                            )
                            > 0
                        ):
                            break
                        lo = hi
                    else:
                        endpoints = []
                        break
                    for _ in range(30):
                        mid = (lo + hi) / 2
                        if (
                            footprint_residual(
                                body, e + end * de * mid, n + end * dn * mid
                            )
                            <= 0
                        ):
                            lo = mid
                        else:
                            hi = mid
                    distance = max(0, lo - 2)
                    endpoints.append(
                        (end, e + end * de * distance, n + end * dn * distance)
                    )
                if len(endpoints) != 2:
                    continue
                for bias in (0, -0.5, 0.5):
                    checkpoint()
                    pair = []
                    for end, x, y in endpoints:
                        azi = (axis + (180 if end == 1 else 0)) % 360
                        dx, dy = sin(radians(azi)), cos(radians(azi))
                        slope = (
                            offset(s, x + dx, y + dy) - offset(s, x - dx, y - dy)
                        ) / 2
                        heel = dict(
                            east=x,
                            north=y,
                            depth=sum(s["reservoir"]["depth"]) / 2 + offset(s, x, y),
                            md=0.0,
                            inclinationDeg=degrees(atan2(1, slope)) - end * bias,
                            azimuthDeg=azi,
                            dlsDegPer100Ft=0.0,
                            phase="landing",
                        )
                        try:
                            tail, _ = lateral(s, heel, settings)
                        except ValueError:
                            continue
                        # Full-pose, full-lateral estimate ONLY allocates search
                        # effort. Final objective selection uses validated costs.
                        approach = float("inf")
                        try:
                            motions = connect(
                                vec(rig),
                                (0, 0, 1),
                                vec(heel),
                                direction(heel["inclinationDeg"], azi),
                                radians(settings["maxDlsDegPer100Ft"]) / 30.48,
                            )
                            approach = 0.0
                            normal = None
                            steering = Steering()
                            for motion in motions:
                                steering = extend(s, steering, motion)
                                cost, normal, reason = motion_cost(
                                    s, motion, settings, normal
                                )
                                approach += cost
                                if reason:
                                    break
                        except ValueError:
                            approach = float("inf")
                        heel["_entryPair"] = (body["id"], round(axis, 6), side, bias)
                        heel["_rigDistance"] = norm(sub(vec(heel), vec(rig)))
                        heel["_entryCost"] = approach + edge_cost(
                            s, vec(heel), vec(tail[-1])
                        )
                        pair.append((tail[-1]["md"], heel))
                    # Keep both feasible ends together. If one is physically
                    # unusable, retain the usable end rather than invent a mate.
                    choices.extend(pair)
    return choices
