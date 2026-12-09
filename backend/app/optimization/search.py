"""Heading-state 3D A*, with material quadrature and diverse-route reuse costs."""

from heapq import heappush, heappop
from itertools import product, count
from math import cos, radians
from .geometry import add, sub, mul, norm, unit, dot, angle
from .field import edge_cost, allowed

DIRECTIONS = [v for v in product((-1, 0, 1), (-1, 0, 1), (0, 1)) if v != (0, 0, 0)]


def astar(s, start, goal, incoming, outgoing, settings, reused=None, checkpoint=None):
    resolution = settings["resolutionM"]
    max_nodes = settings["maxSearchNodes"]
    vectors = [unit(v) for v in DIRECTIONS]
    initial = min(range(len(vectors)), key=lambda i: -dot(incoming, vectors[i]))
    first = (0, 0, 0, initial)

    def location(key):
        return add(start, mul(key[:3], resolution))

    minimum = min([s["hardRock"]["costRate"]] + [l["costRate"] for l in s["layers"]])
    heuristic = lambda v: norm(sub(goal, v)) * minimum
    serial = count()
    heap = [(heuristic(start), next(serial), first)]
    best = {first: 0.0}
    parents = {}
    closed = set()
    edges = {}
    expanded = 0
    kmax = radians(settings["maxDlsDegPer100Ft"]) / 30.48
    best_goal = None
    best_goal_cost = float("inf")
    while heap and expanded < max_nodes:
        priority, _, key = heappop(heap)
        if priority >= best_goal_cost:
            break
        if key in closed:
            continue
        closed.add(key)
        expanded += 1
        here = location(key)
        heading = vectors[key[3]]
        if expanded % 128 == 0 and checkpoint:
            checkpoint(expanded)
        distance = norm(sub(goal, here))
        if distance < resolution * 1.8 and (
            distance < 1e-8
            or (
                angle(heading, sub(goal, here)) <= radians(65)
                and angle(sub(goal, here), outgoing) <= radians(70)
            )
        ):
            completion = best[key] + edge_cost(s, here, goal, resolution / 4)
            if completion < best_goal_cost:
                path = [here]
                node = key
                while node in parents:
                    node = parents[node]
                    path.append(location(node))
                path.reverse()
                if distance > 1e-7:
                    path.append(goal)
                best_goal, best_goal_cost = path, completion
        for i, delta in enumerate(DIRECTIONS):
            v = vectors[i]
            length = resolution * norm(delta)
            turn = angle(heading, v)
            if turn > min(radians(65), kmax * length * 1.5):
                continue
            nxt = tuple(key[j] + delta[j] for j in range(3)) + (i,)
            if nxt in closed:
                continue
            there = location(nxt)
            if not allowed(s, there):
                continue
            edge = (key[:3], nxt[:3])
            if edge not in edges:
                edges[edge] = edge_cost(s, here, there, resolution / 3)
            cost = edges[edge]
            if cost == float("inf"):
                continue
            diversity = (
                0 if not reused else length * minimum * 0.8 * reused.get(nxt[:3], 0)
            )
            g = (
                best[key]
                + cost
                + settings["curvatureWeight"] * turn
                + settings["tortuosityWeight"] * turn * turn / length
                + diversity
            )
            if g >= best.get(nxt, float("inf")):
                continue
            best[nxt] = g
            parents[nxt] = key
            heappush(heap, (g + heuristic(there), next(serial), nxt))
    return best_goal, expanded
