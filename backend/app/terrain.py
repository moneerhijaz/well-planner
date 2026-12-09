"""Seeded geology. Grid horizons use the same triangle interpolation as the renderer."""

from math import cos, sin, sqrt, floor
from random import Random
from .scenario import load_scenario

VERSION = "terrain-v1"


def horizon_depth(scenario, index, east, north):
    terrain = scenario["terrain"]
    nx, nz = terrain["columns"], terrain["rows"]
    x = max(0, min(nx - 1, east / 2400 * (nx - 1)))
    z = max(0, min(nz - 1, north / 1600 * (nz - 1)))
    ix, iz = min(nx - 2, floor(x)), min(nz - 2, floor(z))
    u, v = x - ix, z - iz
    d = terrain["horizons"][index]["depths"]
    a, b, c, e = (
        d[iz * nx + ix],
        d[iz * nx + ix + 1],
        d[(iz + 1) * nx + ix + 1],
        d[(iz + 1) * nx + ix],
    )
    return a + (b - a) * u + (c - b) * v if u >= v else a + (c - e) * u + (e - a) * v


def surface_depth(scenario, east, north):
    return horizon_depth(scenario, 0, east, north) if scenario.get("terrain") else 0.0


def radial_scale(unit, phase, amplitude):
    x, y, z = unit
    return 1 + amplitude * sin(3 * x + phase) * cos(4 * y - phase) * sin(3 * z + 0.5)


def in_body(point, body):
    q = tuple(
        (p - body["center"][axis]) / body["radii"][axis]
        for p, axis in zip(point, ("east", "north", "depth"))
    )
    length = sqrt(sum(v * v for v in q))
    return length < 1e-12 or length <= radial_scale(
        tuple(v / length for v in q), body["phase"], body["amplitude"]
    )


def reservoir_contains(point, scenario):
    if scenario.get("terrain"):
        return in_body(point, scenario["terrain"]["reservoirBody"])
    from .scenario import inside

    return inside(point, scenario["reservoir"])


def generate_scenario(seed):
    rng = Random(seed)
    scenario = load_scenario()
    scenario["id"] = f"{VERSION}-{seed}"
    scenario["rigPad"] = {"east": [0, 2400], "north": [0, 1600]}
    scenario["bounds"]["depth"] = [-300, 2200]
    nx, nz = 41, 29
    # Independent boundary fields: different wavelengths, bearings, phases and
    # amplitudes, with minimum separation preserving valid material volumes.
    horizons = []
    for layer, base in enumerate((0, 460, 1010, 2000)):
        local = Random(seed * 17 + layer * 104729)
        phases = [local.uniform(0, 6.283) for _ in range(4)]
        angle = local.uniform(-1.2, 1.2)
        wavelength = local.uniform(220, 600)
        amplitude = (85, 190, 235, 130)[layer]
        values = []
        for j in range(nz):
            for i in range(nx):
                x, z = i / (nx - 1) * 2400, j / (nz - 1) * 1600
                u, v = x * cos(angle) + z * sin(angle), -x * sin(angle) + z * cos(angle)
                fold = sin(u / wavelength + phases[0]) * cos(
                    v / (wavelength * 0.7) + phases[1]
                )
                ridge = sin(u / (110 + layer * 70) + v / 330 + phases[2])
                basin = cos(x / (620 + layer * 160) - z / 510 + phases[3])
                depth = base + amplitude * fold + (18 + layer * 13) * ridge + 45 * basin
                if layer:
                    depth = max(
                        depth,
                        horizons[-1]["depths"][j * nx + i] + (180, 220, 400)[layer - 1],
                    )
                depth = min(2190, max(-290, depth))
                values.append(round(depth, 5))
        horizons.append(
            {
                "id": ("surface", "soft-medium", "medium-hard", "basement")[layer],
                "depths": values,
            }
        )
    center = {
        "east": rng.uniform(1100, 1650),
        "north": rng.uniform(650, 950),
        "depth": rng.uniform(1360, 1500),
    }
    reservoir = {
        "id": "R1",
        "center": center,
        "radii": {
            "east": rng.uniform(420, 560),
            "north": rng.uniform(300, 430),
            "depth": rng.uniform(125, 175),
        },
        "amplitude": 0.12,
        "phase": rng.uniform(0, 6.283),
    }
    bodies = []
    for i in range(4):
        bodies.append(
            {
                "id": f"hard-{i+1}",
                "center": {
                    "east": rng.uniform(400, 2000),
                    "north": rng.uniform(350, 1250),
                    "depth": rng.uniform(650, 1180),
                },
                "radii": {
                    "east": rng.uniform(170, 340),
                    "north": rng.uniform(150, 310),
                    "depth": rng.uniform(180, 340),
                },
                "amplitude": rng.uniform(0.12, 0.23),
                "phase": rng.uniform(0, 6.283),
            }
        )
    scenario["terrain"] = {
        "seed": seed,
        "version": VERSION,
        "columns": nx,
        "rows": nz,
        "horizons": horizons,
        "hardBodies": bodies,
        "reservoirBody": reservoir,
    }
    for axis in ("east", "north", "depth"):
        scenario["reservoir"][axis] = [
            center[axis] - reservoir["radii"][axis] * 1.12,
            center[axis] + reservoir["radii"][axis] * 1.12,
        ]
    scenario["defaultRig"] = {
        "east": 200,
        "north": 800,
        "depth": surface_depth(scenario, 200, 800),
    }
    return scenario


def terrain_material(point, scenario):
    t = scenario["terrain"]
    if any(in_body(point, b) for b in t["hardBodies"]):
        return "hardRock", scenario["hardRock"]["costRate"]
    east, north, depth = point
    index = (
        0
        if depth < horizon_depth(scenario, 1, east, north)
        else 1 if depth < horizon_depth(scenario, 2, east, north) else 2
    )
    layer = scenario["layers"][index]
    return layer["id"], layer["costRate"]
