"""Cost-aware shortcut proposals and free-waypoint corridor refinement."""

from .geometry import add, mul, corridor_distance, norm, sub, unit, angles
from ..midland import direction
from .field import edge_cost


def simplify(s, reference):
    if len(reference) < 5:
        return reference[:]
    # Preserve the initial vertical and terminal landing tangent.
    middle = reference[1:-1]
    costs = [0.0]
    for a, b in zip(middle, middle[1:]):
        costs.append(costs[-1] + edge_cost(s, a, b))
    result = [reference[0], middle[0]]
    i = 0
    while i < len(middle) - 1:
        chosen = i + 1
        for j in range(len(middle) - 1, i + 1, -1):
            if edge_cost(s, middle[i], middle[j]) <= 1.015 * (costs[j] - costs[i]):
                chosen = j
                break
        result.append(middle[chosen])
        i = chosen
    result.append(reference[-1])
    return result


def proposals(s, reference, corridor):
    base = simplify(s, reference)
    yield base, 1.02
    current = base[:]
    for iteration in range(4):
        revised = current[:]
        for i in range(2, len(current) - 2):
            midpoint = mul(add(current[i - 1], current[i + 1]), 0.5)
            proposed = add(mul(current[i], 0.55), mul(midpoint, 0.45))
            if corridor_distance(proposed, reference) <= corridor:
                revised[i] = proposed
        current = revised
        if iteration in (0, 3):
            yield current[:], 1.02
    yield current[:], 1.3
    # Slide kickoff vertically while preserving the rig's initial orientation.
    for sign in (-1, 1):
        candidate = current[:]
        p = list(candidate[1])
        p[2] += sign * corridor * 0.3
        if (
            p[2] > candidate[0][2] + 10
            and corridor_distance(tuple(p), reference) <= corridor
        ):
            candidate[1] = tuple(p)
            yield candidate, 1.02
    # Move heel and pre-heel together along the landing tangent. The caller
    # re-extends and costs the whole lateral from the new, validated landing.
    tangent = unit(sub(current[-1], current[-2]))
    for sign in (-1, 1):
        shift = mul(tangent, sign * min(50, corridor * 0.25))
        candidate = current[:]
        candidate[-2] = add(candidate[-2], shift)
        candidate[-1] = add(candidate[-1], shift)
        if all(corridor_distance(p, reference) <= corridor for p in candidate[-2:]):
            yield candidate, 1.02
    # Local entry-direction proposals, independent of the global lattice axes.
    inc, azi = angles(tangent)
    length = norm(sub(current[-1], current[-2]))
    for di, da in ((0, -3), (0, 3), (-0.5, 0), (0.5, 0)):
        candidate = current[:]
        candidate[-2] = sub(candidate[-1], mul(direction(inc + di, azi + da), length))
        if corridor_distance(candidate[-2], reference) <= corridor:
            yield candidate, 1.02
    # Local coordinate-perturbation proposals move controls freely inside the corridor;
    # the caller evaluates the continuous full well, not the polyline cost.
    for i in range(2, min(len(current) - 2, 5)):
        for axis in range(3):
            for sign in (-1, 1):
                candidate = current[:]
                p = list(candidate[i])
                p[axis] += sign * corridor * 0.3
                if corridor_distance(tuple(p), reference) <= corridor:
                    candidate[i] = tuple(p)
                    yield candidate, 1.02
