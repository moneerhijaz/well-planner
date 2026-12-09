"""Geometry in meters (east, north, positive-down depth)."""

from math import acos, ceil, degrees, dist, pi, sin, sqrt


def lerp(a, b, t):
    return tuple(x + (y - x) * t for x, y in zip(a, b))


def build_path(start, k, landing, detour, handle, end):
    controls = [
        (*start[:2], k),
        (*start[:2], k + handle),
        (landing - handle, 800, 1425),
        (landing, 800, 1425),
    ]
    points = [start]
    for i in range(301):
        t = i / 300
        weights = ((1 - t) ** 3, 3 * (1 - t) ** 2 * t, 3 * (1 - t) * t * t, t**3)
        p = [sum(w * c[j] for w, c in zip(weights, controls)) for j in range(3)]
        p[1] += detour * sin(pi * t) ** 2
        points.append(tuple(p))
    points.append((end, 800, 1425))
    return points


def resample(points, step=5):
    result = [(points[0], 0.0)]
    cumulative, next_md = 0.0, step
    for a, b in zip(points, points[1:]):
        length = dist(a, b)
        if length < 1e-10:
            continue
        while next_md < cumulative + length - 1e-9:
            result.append((lerp(a, b, (next_md - cumulative) / length), next_md))
            next_md += step
        cumulative += length
    if dist(result[-1][0], points[-1]) > 1e-9:
        result.append((points[-1], cumulative))
    return result


def max_dls(points):
    maximum = 0.0
    for a, b, c in zip(points, points[1:], points[2:]):
        u = tuple(y - x for x, y in zip(a, b))
        v = tuple(y - x for x, y in zip(b, c))
        nu, nv = sqrt(sum(x * x for x in u)), sqrt(sum(x * x for x in v))
        if min(nu, nv) < 1e-9:
            continue
        cosine = max(-1, min(1, sum(x * y for x, y in zip(u, v)) / (nu * nv)))
        maximum = max(maximum, degrees(acos(cosine)) * 30 / ((nu + nv) / 2))
    return maximum


def subsegments(points, step):
    for a, b in zip(points, points[1:]):
        length = dist(a, b)
        n = max(1, ceil(length / step))
        for i in range(n):
            yield lerp(a, b, (i + 0.5) / n), length / n
