"""Multi-goal 3D Hybrid A*: continuous poses and curvature-limited motions.

A shared search tree is guided by several terminal poses. Spatial/orientation
bins merge labels for bounded computation; actual geometry is never snapped.
Distance guidance and state aggregation make this a bounded optimizer, not a
claim of global optimality. Terminal biarcs are checked like any other motion.
"""

from collections import Counter
from dataclasses import dataclass
from heapq import heappush, heappop
from math import ceil, radians
from ..midland import direction, material_at, in_zone
from .geometry import add, sub, mul, dot, norm, unit, angle, point, vec
from .field import allowed, segment_prohibited
from .motion import Motion, connect, steering_directions, cross
from .drillability import Steering, extend


@dataclass
class Label:
    position: tuple
    tangent: tuple
    cost: float
    normal: tuple | None
    parent: int | None
    motion: Motion | None
    steering: Steering = Steering()


def motion_cost(s, motion, settings, previous_normal=None):
    """Arc-length material quadrature and exact curvature penalties.

    Prohibited boxes use chord checks enlarged by each arc's sagitta bound.
    Fine survey/terrain/material validation still checks completed wells.
    """
    if motion.curvature > radians(settings["maxDlsDegPer100Ft"]) / 30.48 + 1e-10:
        return float("inf"), previous_normal, "dogleg_limit"
    count = max(1, ceil(motion.length / 15))
    ds = motion.length / count
    previous = motion.origin
    if not allowed(s, previous):
        return float("inf"), previous_normal, "bounds_or_terrain"
    cost = 0.0
    for j in range(count):
        mid, _ = motion.at((j + 0.5) * ds)
        end, _ = motion.at((j + 1) * ds)
        if segment_prohibited(s, previous, end, motion.curvature * ds * ds / 8 + 1e-6):
            return float("inf"), previous_normal, "prohibited_region"
        if not allowed(s, mid) or not allowed(s, end):
            return float("inf"), previous_normal, "bounds_or_terrain"
        cost += material_at(s, point(mid))[1] * ds
        previous = end
    cost += settings["curvatureWeight"] * motion.curvature * motion.length
    cost += settings["tortuosityWeight"] * motion.curvature**2 * motion.length
    normal = motion.normal
    if normal is not None:
        if previous_normal is not None and dot(normal, previous_normal) < -0.2:
            cost += settings["directionChangeWeight"]
        previous_normal = normal
    return cost, previous_normal, None


def spread_goals(goals, limit, contact_fraction=0.95, contact_tolerance=0.1):
    """Retain near/economical/contact crossings with their opposite entry ends."""
    if goals and all("_entryPair" in h for _, h in goals):
        groups = {}
        for goal in goals:
            groups.setdefault(goal[1]["_entryPair"], []).append(goal)
        remaining_groups = list(groups.values())
        floor = max(length for length, _ in goals) * contact_fraction
        nearest = sorted(
            remaining_groups, key=lambda group: min(h["_rigDistance"] for _, h in group)
        )
        longest = sorted(
            remaining_groups, key=lambda group: -max(length for length, _ in group)
        )
        economical = sorted(
            remaining_groups,
            key=lambda group: min(
                (
                    h["_entryCost"]
                    for length, h in group
                    if length + contact_tolerance >= floor
                ),
                default=float("inf"),
            ),
        )
        selected = []
        used = set()
        # Preserve a near-side crossing, the longest crossing and an economical
        # near-max-contact crossing before adding geometrically diverse pairs.
        for pool in (nearest, longest, economical):
            group = next((g for g in pool if g[0][1]["_entryPair"] not in used), None)
            if group is None or sum(map(len, selected)) + len(group) > limit:
                continue
            selected.append(group)
            used.add(group[0][1]["_entryPair"])

        def separation(group):
            return min(
                sum(((vec(h)[j] - vec(other)[j]) / 400) ** 2 for j in range(3))
                + sum(
                    (
                        direction(h["inclinationDeg"], h["azimuthDeg"])[j]
                        - direction(other["inclinationDeg"], other["azimuthDeg"])[j]
                    )
                    ** 2
                    for j in range(3)
                )
                for _, h in group
                for chosen in selected
                for _, other in chosen
            )

        while selected and sum(map(len, selected)) < limit:
            available = [
                g
                for g in remaining_groups
                if g[0][1]["_entryPair"] not in used
                and sum(map(len, selected)) + len(g) <= limit
            ]
            if not available:
                break
            group = max(available, key=separation)
            selected.append(group)
            used.add(group[0][1]["_entryPair"])
        return [
            goal
            for group in selected
            for goal in sorted(group, key=lambda g: g[1]["_rigDistance"])
        ]
    remaining = list(goals)
    result = []
    features = [
        vec(h) + direction(h["inclinationDeg"], h["azimuthDeg"]) for _, h in remaining
    ]
    distances = [float("inf")] * len(remaining)
    selected = 0
    while remaining and len(result) < limit:
        result.append(remaining.pop(selected))
        center = features.pop(selected)
        distances.pop(selected)
        for i, f in enumerate(features):
            separation = sum(((f[j] - center[j]) / 400) ** 2 for j in range(3))
            separation += sum((f[j] - center[j]) ** 2 for j in range(3, 6))
            distances[i] = min(distances[i], separation)
        if remaining:
            selected = max(range(len(remaining)), key=lambda i: distances[i])
    return result


def search(s, rig, goals, settings, on_solution, on_progress=None, on_branch=None):
    goals = spread_goals(
        goals,
        min(24, max(4, settings["maxEvaluations"] // 8)),
        settings["contactFraction"],
        settings["contactToleranceM"],
    )
    stats = dict(
        expanded=0,
        generated=0,
        rejected=Counter(),
        connections=0,
        solutions=0,
        goals=len(goals),
        freeLandings=0,
        exhausted=False,
    )
    if not goals:
        return stats
    terminals = [
        (vec(h), direction(h["inclinationDeg"], h["azimuthDeg"])) for _, h in goals
    ]
    kmax = radians(settings["maxDlsDegPer100Ft"]) / 30.48
    length = min(settings["resolutionM"], radians(30) / kmax)
    spatial = length * 0.35
    minimum = min([s["hardRock"]["costRate"]] + [l["costRate"] for l in s["layers"]])
    labels = [Label(vec(rig), (0.0, 0.0, 1.0), 0.0, None, None, None)]
    heaps = [[] for _ in goals]
    best = {}
    visited = set()
    best_terminal = [float("inf")] * len(goals)
    free_landings = set()

    def key(label):
        # Last bend normal is part of state because reversals affect future cost.
        return (
            tuple(round(v / spatial) for v in label.position)
            + tuple(round(v / 0.15) for v in label.tangent)
            + tuple(round(v / 0.5) for v in (label.normal or (0, 0, 0)))
            + tuple(
                round(v / radians(15))
                for v in (
                    label.steering.turn,
                    label.steering.heading_travel,
                    label.steering.plane_travel,
                )
            )
        )

    def push(index):
        label = labels[index]
        for g, (p, t) in enumerate(terminals):
            distance = norm(sub(p, label.position))
            turning = angle(label.tangent, t) / kmax
            # Uninflated distance guidance leaves room for early detours.
            # Greedy 2.5x guidance previously chased the target into obstacles
            # and recovered using large, winding terminal connections.
            h = max(distance, turning) * minimum
            heappush(heaps[g], (label.cost + h, index))

    def chain(index):
        result = []
        while labels[index].parent is not None:
            result.append(labels[index].motion)
            index = labels[index].parent
        return result[::-1]

    def terminal(index, g):
        label = labels[index]
        goal, tangent = terminals[g]
        # Only a true lower bound can discard a terminal connection attempt.
        if (
            label.cost + norm(sub(goal, label.position)) * minimum
            > best_terminal[g] * 1.005
        ):
            return
        stats["connections"] += 1
        try:
            finish = connect(label.position, label.tangent, goal, tangent, kmax)
        except ValueError as exc:
            stats["rejected"][str(exc)] += 1
            return
        cost = label.cost
        steering = label.steering
        normal = label.normal
        for motion in finish:
            try:
                steering = extend(s, steering, motion)
            except ValueError as exc:
                stats["rejected"][str(exc)] += 1
                return
            increment, normal, reason = motion_cost(s, motion, settings, normal)
            if reason:
                stats["rejected"][reason] += 1
                return
            cost += increment
        if cost >= best_terminal[g] - 0.01:
            return
        approach = chain(index) + finish
        if not approach:
            return
        # Full-well validation/costing is independent of search quadrature.
        accepted = on_solution(approach, g, stats)
        if accepted:
            best_terminal[g] = cost
            stats["solutions"] += 1

    best[key(labels[0])] = 0
    push(0)
    # All entries get an analytic, fully constrained attempt before expansion.
    for g in range(len(goals)):
        if on_progress:
            on_progress(stats)
        terminal(0, g)
    while stats["expanded"] < settings["maxSearchNodes"]:
        found = False
        for g, heap in enumerate(heaps):
            if stats["expanded"] >= settings["maxSearchNodes"]:
                break
            while heap:
                _, index = heappop(heap)
                label = labels[index]
                if index not in visited and best.get(key(label)) == index:
                    break
            else:
                continue
            found = True
            visited.add(index)
            stats["expanded"] += 1
            if on_progress and stats["expanded"] % 8 == 0:
                on_progress(stats)
            terminal(index, g)
            # A reservoir entry discovered along the tree need not coincide
            # with any sampled terminal guide. Preserve its continuous pose.
            if (
                index
                and abs(label.tangent[2]) <= 0.2588190451
                and in_zone(s, point(label.position))
            ):
                entry_key = key(label)
                if entry_key not in free_landings:
                    free_landings.add(entry_key)
                    stats["connections"] += 1
                    if on_solution(chain(index), -1, stats):
                        stats["solutions"] += 1
                        stats["freeLandings"] += 1
            if on_branch and stats["expanded"] % 32 == 0:
                on_branch(chain(index), stats)
            p, t = label.position, label.tangent
            # Arbitrary 3D bends remain available within the drilling envelope.
            bends = steering_directions(t)
            motions = [Motion(p, t, (0, 0, 0), 0, length)]
            motions += [
                Motion(p, t, b, kmax * f, length) for f in (0.5, 1.0) for b in bends
            ]
            # Continue the current bend plane exactly instead of forcing a
            # change to the nearest discretized toolface direction.
            if label.normal is not None:
                bend = unit(cross(label.normal, t))
                motions.extend(Motion(p, t, bend, kmax * f, length) for f in (0.5, 1.0))
            # A goal-directed bend complements the fixed angular controls, but
            # obeys the same curvature/clearance rules as every other expansion.
            target = unit(sub(terminals[g][0], p))
            perpendicular = sub(target, mul(t, dot(target, t)))
            if norm(perpendicular) > 1e-8:
                k = min(kmax, angle(t, target) / length)
                motions.append(Motion(p, t, unit(perpendicular), k, length))
            for motion in motions:
                stats["generated"] += 1
                try:
                    steering = extend(s, label.steering, motion)
                except ValueError as exc:
                    stats["rejected"][str(exc)] += 1
                    continue
                end, outgoing = motion.end
                # Cheap label pruning precedes expensive geological integration.
                normal = motion.normal or label.normal
                child = Label(
                    end, outgoing, label.cost, normal, index, motion, steering
                )
                state = key(child)
                old = best.get(state)
                lower = label.cost + motion.length * minimum
                if old is not None and labels[old].cost <= lower:
                    continue
                increment, normal, reason = motion_cost(
                    s, motion, settings, label.normal
                )
                if reason:
                    stats["rejected"][reason] += 1
                    continue
                child.cost += increment
                child.normal = normal
                if old is not None and labels[old].cost <= child.cost + 1e-8:
                    continue
                labels.append(child)
                best[state] = len(labels) - 1
                push(len(labels) - 1)
        if not found:
            break
    stats["exhausted"] = stats["expanded"] >= settings["maxSearchNodes"]
    if on_progress:
        on_progress(stats)
    return stats
