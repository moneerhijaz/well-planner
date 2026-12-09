"""Synthetic Midland scenario. Coordinates/MD in metres; input geology in feet."""

from collections import Counter
from random import Random
from math import atan2, ceil, cos, degrees, hypot, isfinite, pi, radians, sin, tan
from .scenario import inside
from .terrain import radial_scale

FT = 0.3048
ID = "midland-wolfcamp-b-synthetic"


def scenario(seed=0, shape="rolling"):
    names = [
        "Composite overburden",
        "Clear Fork",
        "Upper Spraberry",
        "Middle Spraberry",
        "Lower Spraberry",
        "Middle Leonard",
        "Dean",
        "Wolfcamp A",
        "Wolfcamp B",
        "Wolfcamp C",
        "Wolfcamp D (Cline)",
    ]
    tops = [0, 5000, 6500, 6850, 7200, 7550, 7750, 7900, 8250, 8750, 9350, 9900]
    lithologies = [
        "Mixed sedimentary cover",
        "Carbonate-rich beds",
        "Sandstone/siltstone and mudrock",
        "Mudrock and siltstone",
        "Sandstone/siltstone and shale",
        "Calcareous mudrock",
        "Fine sandstone/siltstone",
        "Organic-rich mudrock and carbonate",
        "Organic-rich mudrock and carbonate",
        "Mudrock and carbonate",
        "Organic-rich mudrock",
    ]
    palette = [
        "#b88954",
        "#a8b6c8",
        "#dfbd63",
        "#9176ba",
        "#dd8661",
        "#64a9b7",
        "#d18db3",
        "#9aa6c7",
        "#c59d50",
        "#6f92ce",
        "#30343d",
    ]
    model = dict(
        id=ID if seed == 0 and shape == "rolling" else f"{ID}-{shape}-{seed}",
        units="m",
        bounds=dict(
            east=[-4500 * FT, 6500 * FT],
            north=[-2000 * FT, 16000 * FT],
            depth=[-500, 12000 * FT],
        ),
        rigPad=dict(east=[-4500 * FT, 6500 * FT], north=[-2000 * FT, 16000 * FT]),
        hasOil=seed % 20 not in (1, 3, 4, 5, 6, 7, 8, 9),
        defaultRig=dict(east=0, north=0, depth=0),
        layers=[
            dict(
                id=name,
                minDepth=tops[i] * FT,
                maxDepth=tops[i + 1] * FT,
                costRate=1.5 + i * 0.15,
                lithology=lithologies[i],
                color=palette[i],
            )
            for i, name in enumerate(names)
        ],
        hardRock=dict(
            east=[-250 * FT, 350 * FT],
            north=[200 * FT, 1600 * FT],
            depth=[8000 * FT, 8600 * FT],
            costRate=14,
        ),
        reservoir=dict(
            id="Wolfcamp B landing window",
            east=[-4500 * FT, 6500 * FT],
            north=[-2000 * FT, 16000 * FT],
            depth=[8470 * FT, 8530 * FT],
        ),
        planner=dict(
            sampleStepM=10 * FT,
            demoMaxDlsDegPer30M=8 * 30 / 30.48,
            minContactM=1000 * FT,
        ),
        structure=dict(northGradient=0.004, amplitudeM=12 * FT, wavelengthM=8000 * FT),
        sources=[
            dict(
                title="EIA Wolfcamp regional context",
                url="https://www.eia.gov/todayinenergy/detail.php?id=46016",
            ),
            dict(
                title="HFTS-1 research precedent (not this fictional field)",
                url="https://www.mdpi.com/1996-1073/14/24/8328",
            ),
            dict(
                title="UT BEG regional lithofacies",
                url="https://www.beg.utexas.edu/node/830",
            ),
        ],
    )

    rng = Random(seed)
    if seed:
        model["structure"].update(
            northGradient=rng.choice([-1, 1]) * rng.uniform(0.025, 0.075),
            eastGradient=rng.uniform(-0.06, 0.06),
            amplitudeM=rng.uniform(8, 18) * FT,
            wavelengthM=rng.uniform(7000, 11000) * FT,
            phase=rng.uniform(0, 2 * pi),
            northAmplitudeM=rng.uniform(3, 8) * FT,
            northWavelengthM=rng.uniform(9000, 14000) * FT,
        )
    # Localized oil footprints occupy only part of the expanded world.
    model["oilPatches"] = []
    if model["hasOil"]:
        for i, (east, north) in enumerate(((200, 1600), (-350, 3000))):
            model["oilPatches"].append(
                dict(
                    id=f"oil-{i+1}",
                    center=dict(
                        east=east + rng.uniform(-180, 180),
                        north=north + rng.uniform(-180, 180),
                        depth=8500 * FT,
                    ),
                    radii=dict(
                        east=rng.uniform(550, 750),
                        north=rng.uniform(850, 1150),
                        depth=30 * FT,
                    ),
                    outlineSegments=32,
                    amplitude=rng.uniform(0.08, 0.18),
                    phase=rng.uniform(0, 2 * pi),
                    azimuthDeg=rng.uniform(-25, 25),
                )
            )
    # 40% empty, 55% one patch, 5% two patches across seeds.
    if seed % 20 != 2:
        model["oilPatches"] = model["oilPatches"][:1]
    model["costlyBeds"] = []
    for i in range(rng.randint(7, 10)):
        # Several bodies near common build corridors, plus distributed offsets.
        if i < 3:
            east = rng.uniform(-220, 350)
            north = (300, 850, 1400)[i] + rng.uniform(-180, 180)
            depth = (1100, 1700, 2200)[i] + rng.uniform(-180, 180)
        else:
            east = rng.uniform(-650, 1100)
            north = rng.uniform(100, 3500)
            depth = rng.uniform(700, 2450)
        model["costlyBeds"].append(
            dict(
                id=f"bed-{i+1}",
                center=dict(east=east, north=north, depth=depth),
                radii=dict(
                    east=rng.uniform(190, 430),
                    north=rng.uniform(280, 650),
                    depth=rng.uniform(120, 300),
                ),
                amplitude=rng.uniform(0.12, 0.28),
                phase=rng.uniform(0, 2 * pi),
                azimuthDeg=rng.uniform(0, 180),
            )
        )
    for body in model["costlyBeds"] + model["oilPatches"]:
        a = radians(body["azimuthDeg"])
        rx = body["radii"]["east"]
        ry = body["radii"]["north"]
        for axis, margin in (
            ("east", hypot(rx * cos(a), ry * sin(a)) * (1 + body["amplitude"])),
            ("north", hypot(rx * sin(a), ry * cos(a)) * (1 + body["amplitude"])),
        ):
            body["center"][axis] = max(
                model["bounds"][axis][0] + margin,
                min(model["bounds"][axis][1] - margin, body["center"][axis]),
            )
    columns, rows = 49, 97
    phase = rng.uniform(0, 2 * pi)
    depths = []
    for j in range(rows):
        north = model["bounds"]["north"][0] + j / (rows - 1) * (
            model["bounds"]["north"][1] - model["bounds"]["north"][0]
        )
        for i in range(columns):
            east = model["bounds"]["east"][0] + i / (columns - 1) * (
                model["bounds"]["east"][1] - model["bounds"]["east"][0]
            )
            if shape == "ridges":
                height = 320 * sin(east / 360 + north / 720 + phase) + 100 * cos(
                    north / 290 - phase
                )
            elif shape == "flat":
                height = 1.5 * sin(east / 220 + phase) * cos(north / 350)
            else:
                height = 100 * sin(east / 500 + phase) * cos(
                    north / 420 - phase
                ) + 35 * sin(north / 340 + east / 620)
            depths.append(-height)
    model["surface"] = dict(
        seed=seed, shape=shape, columns=columns, rows=rows, depths=depths
    )
    model["defaultRig"]["depth"] = surface_depth(model, 0, 0)
    return model


def offset(s, east, north):
    structure = s["structure"]
    return (
        structure["northGradient"] * north
        + structure.get("eastGradient", 0) * east
        + structure["amplitudeM"]
        * sin(2 * pi * east / structure["wavelengthM"] + structure.get("phase", 0))
        + structure.get("northAmplitudeM", 0)
        * sin(2 * pi * north / structure.get("northWavelengthM", 1))
    )


def normalized_xy(body, east, north):
    a = radians(body["azimuthDeg"])
    x, y = east - body["center"]["east"], north - body["center"]["north"]
    return (
        (cos(a) * x + sin(a) * y) / body["radii"]["east"],
        (-sin(a) * x + cos(a) * y) / body["radii"]["north"],
    )


def footprint_radius(body, angle):
    """Exact ray intersection with the same irregular polygon rendered by the UI."""

    def vertex(theta):
        return 1 + body["amplitude"] * (
            0.7 * sin(3 * theta + body["phase"])
            + 0.3 * cos(5 * theta - body["phase"])
            + 0.45 * sin(11 * theta + 2 * body["phase"])
            + 0.25 * cos(17 * theta - body["phase"])
        )

    segments = body.get("outlineSegments", 0)
    if not segments:
        return 1 + body["amplitude"] * (
            0.7 * sin(3 * angle + body["phase"]) + 0.3 * cos(5 * angle - body["phase"])
        )
    angle %= 2 * pi
    step = 2 * pi / segments
    a = int(angle / step) * step
    b = a + step
    r0, r1 = vertex(a), vertex(b)
    return r0 * r1 * sin(step) / (r1 * sin(b - angle) + r0 * sin(angle - a))


def footprint_residual(body, east, north):
    x, y = normalized_xy(body, east, north)
    return hypot(x, y) - footprint_radius(body, atan2(y, x))


def bed_contains(body, east, north, local_depth):
    x, y = normalized_xy(body, east, north)
    z = (local_depth - body["center"]["depth"]) / body["radii"]["depth"]
    length = (x * x + y * y + z * z) ** 0.5
    if length < 1e-12:
        return True
    if length > 1 + body["amplitude"]:
        return False
    return length <= radial_scale(
        (x / length, y / length, z / length), body["phase"], body["amplitude"]
    )


def in_zone(s, p):
    return bool(
        s.get("hasOil", True)
        and any(
            footprint_residual(b, p["east"], p["north"]) <= 1e-9
            for b in s.get("oilPatches", [])
        )
        and s["reservoir"]["depth"][0] - 1e-9
        <= p["depth"] - offset(s, p["east"], p["north"])
        <= s["reservoir"]["depth"][1] + 1e-9
    )


def direction(inc, azi):
    i, a = radians(inc), radians(azi)
    return (sin(i) * sin(a), sin(i) * cos(a), cos(i))


def minimum_curvature(ds, inc1, azi1, inc2, azi2):
    """Displacement and dogleg radians; azimuth wrapping follows unit vectors."""
    u, v = direction(inc1, azi1), direction(inc2, azi2)
    cross = (
        u[1] * v[2] - u[2] * v[1],
        u[2] * v[0] - u[0] * v[2],
        u[0] * v[1] - u[1] * v[0],
    )
    beta = atan2(sum(x * x for x in cross) ** 0.5, sum(a * b for a, b in zip(u, v)))
    rf = 1 if beta < 1e-10 else 2 * tan(beta / 2) / beta
    return tuple(ds / 2 * rf * (a + b) for a, b in zip(u, v)), beta


def profile(s, rig, build_rate, azimuth, landing_bias=0):
    # Inclination matches the regional north dip. East sinusoid remains a real
    # occupancy test; no hidden path snapping to the target surface.
    a = radians(azimuth)
    slope = s["structure"]["northGradient"] * cos(a) + s["structure"].get(
        "eastGradient", 0
    ) * sin(a)
    inclination = degrees(atan2(1, slope))
    radius = 18000 / (pi * build_rate) * FT
    departure = radius * (1 - cos(radians(inclination)))
    heel_e, heel_n = rig["east"] + departure * sin(a), rig["north"] + departure * cos(a)
    landing_depth = 8500 * FT + offset(s, heel_e, heel_n) + landing_bias * FT
    kop = landing_depth - radius * sin(radians(inclination))
    build_md = radius * radians(inclination)
    heel_md = kop - rig["depth"] + build_md
    lateral = 7500 * FT
    points = [
        dict(
            **rig,
            md=0.0,
            inclinationDeg=0.0,
            azimuthDeg=azimuth,
            dlsDegPer100Ft=0.0,
            phase="vertical",
            inZone=False,
        )
    ]
    for phase, length, start_inc, end_inc in [
        ("vertical", kop - rig["depth"], 0, 0),
        ("build", build_md, 0, inclination),
        ("lateral", lateral, inclination, inclination),
    ]:
        count = max(1, ceil(length / s["planner"]["sampleStepM"]))
        for j in range(1, count + 1):
            inc = start_inc + (end_inc - start_inc) * j / count
            prev = points[-1]
            delta, beta = minimum_curvature(
                length / count, prev["inclinationDeg"], azimuth, inc, azimuth
            )
            p = dict(
                zip(
                    ("east", "north", "depth"),
                    (prev[k] + d for k, d in zip(("east", "north", "depth"), delta)),
                )
            )
            p.update(
                md=prev["md"] + length / count,
                inclinationDeg=inc,
                azimuthDeg=azimuth,
                dlsDegPer100Ft=degrees(beta) * 30.48 / (length / count),
                phase=phase,
            )
            p["inZone"] = in_zone(s, p)
            points.append(p)
    return points, kop, heel_md


def zone_length(s, a, b):
    """Split short station chords at vertical and lateral footprint crossings.

    Each half interval is bracketed separately; tangent contacts shorter than
    half a survey interval remain a numerical boundary approximation.
    """

    def point(t):
        return {k: a[k] + (b[k] - a[k]) * t for k in ("east", "north", "depth")}

    def local(t):
        p = point(t)
        return p["depth"] - offset(s, p["east"], p["north"])

    fields = [
        lambda t, depth=depth: local(t) - depth for depth in s["reservoir"]["depth"]
    ]
    fields += [
        lambda t, body=body: footprint_residual(
            body, point(t)["east"], point(t)["north"]
        )
        for body in s.get("oilPatches", [])
    ]
    cuts = [0.0, 0.5, 1.0]
    for field in fields:
        for low, high in ((0.0, 0.5), (0.5, 1.0)):
            if field(low) * field(high) < 0:
                for _ in range(30):
                    mid = (low + high) / 2
                    if field(low) * field(mid) <= 0:
                        high = mid
                    else:
                        low = mid
                cuts.append((low + high) / 2)
    cuts.sort()
    return (b["md"] - a["md"]) * sum(
        v - u for u, v in zip(cuts, cuts[1:]) if in_zone(s, point((u + v) / 2))
    )


def material_at(s, p):
    local = p["depth"] - offset(s, p["east"], p["north"])
    if any(
        bed_contains(body, p["east"], p["north"], local) for body in s["costlyBeds"]
    ):
        return "hardRock", s["hardRock"]["costRate"]
    layer = next(
        (l for l in s["layers"] if l["minDepth"] <= local < l["maxDepth"]), None
    )
    if layer is None:
        # Terrain can rise above the common datum; this remains overburden.
        layer = (
            s["layers"][0] if local < s["layers"][0]["minDepth"] else s["layers"][-1]
        )
    return layer["id"], layer["costRate"]


def material_segments(s, a, b):
    """Adaptive chord integration; resolve detected material crossings to 1 mm MD.

    Tiny tangent inclusions between all three probes remain sampling uncertainty.
    """

    def midpoint(a, b):
        return {k: (a[k] + b[k]) / 2 for k in ("east", "north", "depth", "md")}

    def split(a, b, ma, mb):
        m = midpoint(a, b)
        mm = material_at(s, m)
        if ma == mb == mm or b["md"] - a["md"] <= 0.001:
            yield a, b, mm
        else:
            yield from split(a, m, ma, mm)
            yield from split(m, b, mm, mb)

    yield from split(a, b, material_at(s, a), material_at(s, b))


def evaluate(s, points, kop, heel_md):
    lengths = {l["id"]: 0.0 for l in s["layers"]}
    lengths["hardRock"] = 0.0
    cost = contact = total_contact = 0.0
    for a, b in zip(points, points[1:]):
        for start, end, (name, rate) in material_segments(s, a, b):
            ds = end["md"] - start["md"]
            lengths[name] += ds
            cost += ds * rate
        if b["phase"] == "lateral" or s["planner"].get("countApproachContact"):
            productive = zone_length(s, a, b)
            total_contact += productive
            if b["phase"] == "lateral":
                contact += productive
    end = points[-1]
    length = end["md"]
    lateral = length - heel_md
    return (
        dict(
            lengthM=length,
            mdM=length,
            tvdM=end["depth"],
            horizontalDisplacementM=hypot(
                end["east"] - points[0]["east"], end["north"] - points[0]["north"]
            ),
            costCU=cost,
            hardRockM=lengths["hardRock"],
            hardRockFraction=lengths["hardRock"] / length,
            reservoirContactM=total_contact,
            maxDlsDegPer30M=max(p["dlsDegPer100Ft"] for p in points) * 30 / 30.48,
            heelMdM=heel_md,
            kopM=kop,
            lateralLengthM=lateral,
            lateralInZoneM=contact,
            lateralInZonePercent=100 * contact / lateral,
        ),
        lengths,
    )


def surface_depth(s, east, north):
    t = s["surface"]
    x = max(
        0,
        min(
            t["columns"] - 1,
            (east - s["bounds"]["east"][0])
            / (s["bounds"]["east"][1] - s["bounds"]["east"][0])
            * (t["columns"] - 1),
        ),
    )
    y = max(
        0,
        min(
            t["rows"] - 1,
            (north - s["bounds"]["north"][0])
            / (s["bounds"]["north"][1] - s["bounds"]["north"][0])
            * (t["rows"] - 1),
        ),
    )
    i, j = min(t["columns"] - 2, int(x)), min(t["rows"] - 2, int(y))
    u, v = x - i, y - j
    a, b = t["depths"][j * t["columns"] + i : j * t["columns"] + i + 2]
    d, c = t["depths"][(j + 1) * t["columns"] + i : (j + 1) * t["columns"] + i + 2]
    return a + (b - a) * u + (c - b) * v if u >= v else a + (c - d) * u + (d - a) * v


def directional_profile(s, rig, rate, azimuth, kickoff_md, hold_inc, bias):
    """Vertical, circular build, inclined hold, circular landing, lateral.

    Solve hold MD against the actual dipping target, not a fixed endpoint.
    All inclination transitions use the specified circular-build rate.
    """
    azi = radians(azimuth)
    de, dn = sin(azi), cos(azi)
    slope = (
        s["structure"]["northGradient"] * dn
        + s["structure"].get("eastGradient", 0) * de
    )
    inc = degrees(atan2(1, slope))
    radius = 18000 / (pi * rate) * FT
    circular_departure = radius * (1 - cos(radians(inc)))
    circular_vertical = radius * sin(radians(inc))

    def heel(hold):
        dep = circular_departure + hold * sin(radians(hold_inc))
        return dict(
            east=rig["east"] + dep * de,
            north=rig["north"] + dep * dn,
            depth=rig["depth"]
            + kickoff_md
            + circular_vertical
            + hold * cos(radians(hold_inc)),
        )

    def residual(hold):
        p = heel(hold)
        return p["depth"] - (
            sum(s["reservoir"]["depth"]) / 2
            + offset(s, p["east"], p["north"])
            + bias * FT
        )

    lo, hi = 0.0, 10000.0
    if residual(lo) > 0 or residual(hi) < 0:
        return None
    for _ in range(45):
        mid = (lo + hi) / 2
        if residual(mid) > 0:
            hi = mid
        else:
            lo = mid
    hold = (lo + hi) / 2
    h = heel(hold)
    if not in_zone(s, h):
        return None
    # Trace a straight lateral to the first true oil/window boundary.
    tangent = direction(inc, azimuth)

    def along(md):
        return {k: h[k] + v * md for k, v in zip(("east", "north", "depth"), tangent)}

    maximum = s["planner"].get("maxLateralM", 7500 * FT)
    low, high = 0.0, maximum
    hit_boundary = False
    for j in range(1, ceil(maximum / (20 * FT)) + 1):
        distance = min(maximum, j * 20 * FT)
        if not in_zone(s, along(distance)):
            hit_boundary = True
            low, high = max(0, distance - 20 * FT), distance
            for _ in range(32):
                mid = (low + high) / 2
                if in_zone(s, along(mid)):
                    low = mid
                else:
                    high = mid
            break
    lateral = max(0.0, low - FT) if hit_boundary else maximum
    if lateral < s["planner"].get("minimumLateralM", 1000 * FT):
        return None
    points = [
        dict(
            **rig,
            md=0.0,
            inclinationDeg=0.0,
            azimuthDeg=azimuth,
            dlsDegPer100Ft=0.0,
            phase="vertical",
            inZone=False,
        )
    ]
    heel_md = kickoff_md + radius * radians(inc) + hold
    for phase, length, start_inc, end_inc in [
        ("vertical", kickoff_md, 0, 0),
        ("build", radius * radians(hold_inc), 0, hold_inc),
        ("hold", hold, hold_inc, hold_inc),
        ("build", radius * radians(inc - hold_inc), hold_inc, inc),
        ("lateral", lateral, inc, inc),
    ]:
        count = max(1, ceil(length / s["planner"]["sampleStepM"]))
        for j in range(1, count + 1):
            current = start_inc + (end_inc - start_inc) * j / count
            previous = points[-1]
            delta, beta = minimum_curvature(
                length / count, previous["inclinationDeg"], azimuth, current, azimuth
            )
            p = {k: previous[k] + d for k, d in zip(("east", "north", "depth"), delta)}
            p.update(
                md=previous["md"] + length / count,
                inclinationDeg=current,
                azimuthDeg=azimuth,
                dlsDegPer100Ft=degrees(beta) * 30.48 / (length / count),
                phase=phase,
            )
            p["inZone"] = in_zone(s, p)
            points.append(p)
    return points, rig["depth"] + kickoff_md, heel_md


def choose_midland_alternatives(candidates):
    if not candidates:
        return [], {}
    # Cheapest total cost subject to contact, curvature and distinctness constraints.
    # Maximum contact has no cost term, including in its deterministic tie-break.
    keys = {
        "lowestCost": lambda c: (
            c["metrics"]["costCU"],
            -c["metrics"]["lateralInZoneM"],
            c["id"],
        ),
        "maxContact": lambda c: (-c["metrics"]["lateralInZoneM"], c["id"]),
    }
    contact = min(candidates, key=keys["maxContact"])

    def different_path(c):
        if c["id"] == contact["id"]:
            return False
        if "parameters" not in c or "parameters" not in contact:
            return True
        # Avoid offering near-identical parameter variants as separate paths.
        p, q = c["parameters"]["landing"], contact["parameters"]["landing"]
        if hypot(p["east"] - q["east"], p["north"] - q["north"]) >= 100:
            return True
        if "points" in c and "points" in contact:
            for fraction in (0.25, 0.5, 0.75):
                a = min(
                    c["points"],
                    key=lambda p: abs(p["md"] - fraction * c["metrics"]["heelMdM"]),
                )
                b = min(
                    contact["points"],
                    key=lambda p: abs(
                        p["md"] - fraction * contact["metrics"]["heelMdM"]
                    ),
                )
                if hypot(a["east"] - b["east"], a["north"] - b["north"]) >= 100:
                    return True
        return False

    different = [c for c in candidates if different_path(c)]
    cost = min(different or [contact], key=keys["lowestCost"])
    winners = {"lowestCost": cost["id"], "maxContact": contact["id"]}
    by_id = {c["id"]: c for c in candidates}
    return [
        dict(by_id[id], categories=[k for k, v in winners.items() if v == id])
        for id in dict.fromkeys(winners.values())
    ], winners


def summarize_targets(s, candidates, winners):
    targets = []
    for body in s["oilPatches"]:
        eligible = [
            r
            for r in candidates
            if footprint_residual(
                body,
                r["parameters"]["landing"]["east"],
                r["parameters"]["landing"]["north"],
            )
            <= 1e-9
        ]
        best = (
            min(
                eligible,
                key=lambda r: (
                    -r["metrics"].get(
                        "reservoirContactM", r["metrics"]["lateralInZoneM"]
                    ),
                    r["id"],
                ),
            )
            if eligible
            else None
        )
        targets.append(
            dict(
                bodyId=body["id"],
                feasibleCount=len(eligible),
                maxContactM=(
                    best["metrics"].get(
                        "reservoirContactM", best["metrics"]["lateralInZoneM"]
                    )
                    if best
                    else 0
                ),
                routeId=best["id"] if best else None,
                selected=any(r["id"] == winners.get("maxContact") for r in eligible),
            )
        )
    selected_target = next((t["bodyId"] for t in targets if t["selected"]), None)
    for target in targets:
        target["selected"] = target["bodyId"] == selected_target
    return targets


def legacy_plan_midland(s, rig, on_progress=None, on_candidate=None):

    if (
        not all(isfinite(v) for v in rig.values())
        or not all(
            s["bounds"][k][0] <= rig[k] <= s["bounds"][k][1] for k in ("east", "north")
        )
        or abs(rig["depth"] - surface_depth(s, rig["east"], rig["north"])) > 0.01
    ):
        raise ValueError(
            "Rig must follow the local terrain within the full surface extent"
        )
    if not s.get("hasOil", True):
        return dict(
            scenarioId=s["id"],
            units="m",
            rig=rig,
            alternatives=[],
            winners={},
            diagnostics=dict(candidateCount=0, feasibleCount=0, rejectedByReason={}),
            warnings=[
                "No oil target in this generated scenario. No trajectories were ranked."
            ],
        )

    class Candidates(list):
        def append(self, route):
            super().append(route)
            if on_progress:
                on_progress(count, self)

    candidates = Candidates()
    rejected = Counter()
    count = 0
    headings = []
    for patch in s["oilPatches"]:
        center = patch["center"]
        base = (
            degrees(atan2(center["east"] - rig["east"], center["north"] - rig["north"]))
            % 360
        )
        headings.extend((base + turn) % 360 for turn in (-30.0, -15.0, 0.0, 15.0, 30.0))
    for rate in (5.0, 8.0):
        for azi in sorted(set(headings)):
            for kickoff, hold_inc in (
                (300.0, 15.0),
                (500.0, 30.0),
                (500.0, 45.0),
                (300.0, 55.0),
                (1000.0, 20.0),
            ):
                for bias in (-15.0, 0.0, 15.0):
                    count += 1
                    if on_progress:
                        on_progress(count, candidates)
                    result = directional_profile(
                        s, rig, rate, azi, kickoff, hold_inc, bias
                    )
                    if result is None:
                        rejected["landing_or_scope"] += 1
                        continue
                    points, kop, heel_md = result
                    if on_candidate:
                        on_candidate(count, points, "Direct approaches")
                    metrics, lengths = evaluate(s, points, kop, heel_md)
                    reason = None
                    if not all(
                        inside((p["east"], p["north"], p["depth"]), s["bounds"])
                        for p in points
                    ):
                        reason = "bounds"
                    elif any(
                        p["depth"] < surface_depth(s, p["east"], p["north"]) - 0.01
                        for p in points
                    ):
                        reason = "above_ground"
                    elif not in_zone(s, points[-1]):
                        reason = "toe_outside_window"
                    elif (
                        metrics["maxDlsDegPer30M"]
                        > s["planner"]["demoMaxDlsDegPer30M"] + 1e-8
                    ):
                        reason = "demo_dls"
                    elif metrics["lateralInZoneM"] < s["planner"]["minContactM"]:
                        reason = "insufficient_contact"
                    if reason:
                        rejected[reason] += 1
                        continue
                    heel = min(points, key=lambda p: abs(p["md"] - heel_md))
                    point = lambda p: {k: p[k] for k in ("east", "north", "depth")}
                    candidates.append(
                        dict(
                            id=f"midland-{rate}-{azi:.3f}-{kickoff}-{hold_inc}-{bias}",
                            categories=[],
                            points=points,
                            metrics=metrics,
                            materialLengthsM=lengths,
                            parameters=dict(
                                kickoffDepth=kop,
                                landingEast=heel["east"],
                                detourNorth=0,
                                handle=0,
                                endEast=points[-1]["east"],
                                landing=point(heel),
                                endpoint=point(points[-1]),
                                headingDeg=azi,
                                lateralStopReason=(
                                    "cap"
                                    if metrics["lateralLengthM"] >= 7500 * FT - 0.01
                                    else "boundary"
                                ),
                            ),
                        )
                    )
    # Rock-aware approach alternatives retain the direct route for comparison.
    from .midland_detours import crossed_hold_beds, detour_profile, shortened_scope

    if on_candidate:
        on_candidate(count, None, "Checking rock crossings")
    if on_progress:
        on_progress(count, candidates)
    direct = list(candidates)
    seeded = [
        (r, crossed_hold_beds(s, r))
        for r in sorted(direct, key=lambda r: r["metrics"]["costCU"])
    ]
    seeded = [(r, beds) for r, beds in seeded if beds][:8]
    for source, beds in seeded:
        body_id, lo, hi = beds[0]
        for amplitude in (-50.0, -30.0, 30.0, 50.0):
            count += 1
            if on_progress:
                on_progress(count, candidates)
            result = detour_profile(s, source, (lo, hi), amplitude)
            if result is None:
                rejected["detour_geometry"] += 1
                continue
            points, kop, heel_md = result
            if on_candidate:
                on_candidate(count, points, "Rock detours")
            if (
                max(p["dlsDegPer100Ft"] for p in points)
                > s["planner"]["demoMaxDlsDegPer30M"] * 30.48 / 30 + 1e-8
            ):
                rejected["detour_dls"] += 1
                continue
            if any(
                not inside((p["east"], p["north"], p["depth"]), s["bounds"])
                or p["depth"] < surface_depth(s, p["east"], p["north"]) - 0.01
                for p in points
            ):
                rejected["detour_bounds"] += 1
                continue
            heel = min(points, key=lambda p: abs(p["md"] - heel_md))
            if not in_zone(s, heel) or not in_zone(s, points[-1]):
                rejected["detour_target"] += 1
                continue
            metrics, lengths = evaluate(s, points, kop, heel_md)
            old = source["metrics"]
            if metrics["lateralInZoneM"] < old["lateralInZoneM"] - 0.01:
                rejected["detour_contact_loss"] += 1
                continue
            if metrics["costCU"] >= old["costCU"] - 1e-6:
                rejected["detour_not_cheaper"] += 1
                continue
            if metrics["hardRockM"] >= old["hardRockM"] - 1e-6:
                rejected["detour_no_avoidance"] += 1
                continue
            candidates.append(
                dict(
                    source,
                    id=f'{source["id"]}-avoid-{body_id}-{amplitude}',
                    points=points,
                    metrics=metrics,
                    materialLengthsM=lengths,
                    parameters=dict(
                        source["parameters"],
                        kickoffDepth=kop,
                        landingEast=heel["east"],
                        landing={k: heel[k] for k in ("east", "north", "depth")},
                        endpoint={k: points[-1][k] for k in ("east", "north", "depth")},
                        endEast=points[-1]["east"],
                    ),
                    steering=dict(
                        bodyId=body_id,
                        sourceRouteId=source["id"],
                        amplitudeDeg=amplitude,
                        baselineCostCU=old["costCU"],
                        detourCostCU=metrics["costCU"],
                        savedCostCU=old["costCU"] - metrics["costCU"],
                        extraLengthM=metrics["mdM"] - old["mdM"],
                        baselineHardRockM=old["hardRockM"],
                        detourHardRockM=metrics["hardRockM"],
                        baselineContactM=old["lateralInZoneM"],
                        detourContactM=metrics["lateralInZoneM"],
                    ),
                )
            )
    # Compare drilling scopes explicitly: minimum required contact, half, and full.
    # Otherwise every cost candidate is forced to drill the longest possible lateral.
    source_by_id = {r["id"]: r for r in direct}
    for source in list(candidates):
        full = source["metrics"]["lateralLengthM"]
        for length in sorted(
            set(
                (
                    s["planner"]["minContactM"],
                    max(s["planner"]["minContactM"], full / 2),
                )
            )
        ):
            if length >= full - 0.01:
                continue
            count += 1
            if on_progress:
                on_progress(count, candidates)
            route = shortened_scope(s, source, length)
            if on_candidate:
                on_candidate(count, route["points"], "Lateral lengths")
            if route["metrics"]["lateralInZoneM"] < s["planner"]["minContactM"] - 1e-6:
                rejected["scope_contact"] += 1
                continue
            route["parameters"]["lateralStopReason"] = "scope"
            if source.get("steering"):
                baseline = shortened_scope(
                    s, source_by_id[source["steering"]["sourceRouteId"]], length
                )
                old, new = baseline["metrics"], route["metrics"]
                if new["costCU"] >= old["costCU"] - 1e-6:
                    rejected["scope_detour_not_cheaper"] += 1
                    continue
                route["steering"] = dict(
                    source["steering"],
                    baselineCostCU=old["costCU"],
                    detourCostCU=new["costCU"],
                    savedCostCU=old["costCU"] - new["costCU"],
                    baselineContactM=old["lateralInZoneM"],
                    detourContactM=new["lateralInZoneM"],
                    baselineHardRockM=old["hardRockM"],
                    detourHardRockM=new["hardRockM"],
                )
            candidates.append(route)
    alternatives, winners = choose_midland_alternatives(candidates)
    targets = summarize_targets(s, candidates, winners)
    from .midland_review import review_route

    for route in alternatives:
        if on_candidate:
            on_candidate(count, None, "Checking selected routes")
        if on_progress:
            on_progress(count, candidates)
        route["review"], route["calculations"] = review_route(s, route, candidates)
    return dict(
        targetComparisons=targets,
        scenarioId=s["id"],
        units="m",
        rig=rig,
        alternatives=alternatives,
        winners=winners,
        diagnostics=dict(
            candidateCount=count,
            feasibleCount=len(candidates),
            rejectedByReason=dict(rejected),
        ),
        warnings=[
            "Synthetic model; oil presence is a scenario flag, not a discovery or production forecast.",
            f"Bounded search of {count} direct, rock-detour and lateral-scope candidates; not global optimization.",
            "Lateral lengths and endpoints vary with surface location; compare the displayed scope.",
            "Inclined sections and circular transitions respect the synthetic DLS limit.",
        ],
    )


def plan_midland(
    s, rig, on_progress=None, on_candidate=None, settings=None, on_artifact=None
):
    from .optimization.planner import plan_optimized

    return plan_optimized(s, rig, settings, on_progress, on_candidate, on_artifact)
