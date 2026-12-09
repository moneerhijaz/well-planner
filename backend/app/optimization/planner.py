"""Conventional baselines and direct curvature-constrained 3D motion search."""

from collections import Counter
from copy import deepcopy
from math import atan2, cos, degrees, isfinite, radians, sin
from time import monotonic
from ..models import OptimizationSettings
from ..midland import (
    FT,
    directional_profile,
    surface_depth,
    offset,
    footprint_residual,
    summarize_targets,
)
from .geometry import vec, point, sub, norm
from .trajectory import make_route
from .hybrid import search as hybrid_search
from .motion import stations as motion_stations
from .entries import targets
from .selection import choose, pareto


class BudgetReached(Exception):
    pass


def conventional_entry_trials(s, rig, settings):
    """Solve conventional hold inclination for actual reservoir landing points.

    Fixed hold-angle grids can miss most of a small oil footprint. Sample the
    reachable footprint along each heading, then solve the same build/hold/build
    geometry backwards from those landings. Final profiles still use the normal
    survey construction and physical validation.
    """
    for body in s["oilPatches"]:
        center = body["center"]
        bearing = degrees(
            atan2(center["east"] - rig["east"], center["north"] - rig["north"])
        )
        reach = norm(sub(vec(center), vec(rig))) + 2 * max(
            body["radii"]["east"], body["radii"]["north"]
        )
        for turn in (0, -7.5, 7.5, -15, 15, -30, 30):
            azi = bearing + turn
            de, dn = sin(radians(azi)), cos(radians(azi))

            def inside(distance):
                return (
                    footprint_residual(
                        body, rig["east"] + de * distance, rig["north"] + dn * distance
                    )
                    <= 0
                )

            samples = [reach * j / 256 for j in range(257)]
            hits = [j for j, d in enumerate(samples) if inside(d)]
            if not hits:
                continue
            lo, hi = samples[max(0, hits[0] - 1)], samples[hits[0]]
            for _ in range(30):
                mid = (lo + hi) / 2
                if inside(mid):
                    hi = mid
                else:
                    lo = mid
            entry = hi
            end = samples[hits[-1]]
            slope = (
                s["structure"]["northGradient"] * dn
                + s["structure"].get("eastGradient", 0) * de
            )
            landing_inc = atan2(1, slope)
            for fraction in (0.01, 0.2, 0.5):
                distance = entry + fraction * (end - entry)
                e, n = rig["east"] + de * distance, rig["north"] + dn * distance
                for rate in (
                    settings["maxDlsDegPer100Ft"] * 0.7,
                    settings["maxDlsDegPer100Ft"],
                ):
                    radius = 30.48 / radians(rate)
                    for kick in (300, 500, 1000):
                        for bias in (0, -15, 15):
                            depth = (
                                sum(s["reservoir"]["depth"]) / 2
                                + offset(s, e, n)
                                + bias * FT
                            )
                            horizontal = distance - radius * (1 - cos(landing_inc))
                            vertical = (
                                depth - rig["depth"] - kick - radius * sin(landing_inc)
                            )
                            hold_inc = degrees(atan2(horizontal, vertical))
                            if (
                                horizontal > 0
                                and vertical > 0
                                and 0 < hold_inc < degrees(landing_inc)
                            ):
                                yield rate, azi, kick, hold_inc, bias


def spread_conventional_trials(trials):
    """Cover the parameter space before refining nearby conventional profiles.

    Deterministic farthest-point ordering avoids a budget truncating nested
    loops before other headings, kickoff depths or landing depths are tested.
    Distances only allocate evaluations; they never affect objective ranking.
    """
    remaining = list(dict.fromkeys(trials))
    if not remaining:
        return
    rates = [t[0] for t in remaining]
    rate_span = max(max(rates) - min(rates), 1e-9)

    def feature(t):
        rate, azi, kick, inc, bias = t
        return (
            rate / rate_span,
            cos(radians(azi)),
            sin(radians(azi)),
            kick / 700,
            inc / 40,
            bias / 30,
        )

    features = [feature(t) for t in remaining]
    distances = [float("inf")] * len(remaining)
    chosen = 0
    while remaining:
        trial = remaining.pop(chosen)
        center = features.pop(chosen)
        distances.pop(chosen)
        yield trial
        for i, f in enumerate(features):
            distances[i] = min(
                distances[i], sum((a - b) ** 2 for a, b in zip(f, center))
            )
        if remaining:
            chosen = max(range(len(remaining)), key=lambda i: distances[i])


def plan_optimized(
    s, rig, settings=None, on_progress=None, on_candidate=None, on_artifact=None
):
    settings = OptimizationSettings.model_validate(settings or {}).model_dump()
    s = deepcopy(s)
    s["planner"]["maxLateralM"] = settings["maxLateralM"]
    s["planner"]["minimumLateralM"] = 0.01
    s["planner"]["countApproachContact"] = True
    s["planner"]["demoMaxDlsDegPer30M"] = settings["maxDlsDegPer100Ft"] * 30 / 30.48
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
    start = monotonic()
    candidates = []
    rejected = Counter()
    evaluated = 0
    references = 0
    reference_attempts = 0
    reference_rejections = Counter()
    attempts = 0
    expanded = 0
    active_expanded = 0
    motion_stats = {}
    exhausted = False
    artifacts = []

    def emit(points, kind, phase, corridor=0, reason=""):
        if points:
            stride = max(1, (len(points) + 119) // 120)
            sample = points[::stride]
            if sample[-1] is not points[-1]:
                sample.append(points[-1])
            artifacts.append(
                dict(
                    id=f"search-{len(artifacts)}",
                    kind=kind,
                    points=[point(vec(p)) for p in sample],
                    corridorM=corridor,
                    reason=reason,
                )
            )
            if on_artifact:
                on_artifact(artifacts[-1])
        if on_candidate:
            on_candidate(evaluated, points, phase)

    def checkpoint(_=0):
        nonlocal active_expanded
        if _:
            active_expanded = _
        if _ and on_candidate:
            on_candidate(
                evaluated, None, f"3D pose search · {expanded + _} states expanded"
            )
        if on_progress:
            on_progress(evaluated, candidates)
        if monotonic() - start > settings["maxRuntimeS"]:
            raise BudgetReached("time_budget")

    def record(approach, method, reference=None, corridor=None):
        nonlocal evaluated
        if evaluated >= settings["maxEvaluations"]:
            raise BudgetReached("evaluation_budget")
        evaluated += 1
        accepted = False
        try:
            route = make_route(
                s,
                approach,
                settings,
                f"{method}-{evaluated}",
                method,
                reference,
                corridor,
            )
            route["metrics"]["runtimeS"] = monotonic() - start
            candidates.append(route)
            accepted = True
            if reference:
                emit(
                    [point(p) for p in reference],
                    "reference",
                    "Reference path",
                    corridor or 0,
                )
            emit(
                route["points"], "smoothed", "Validated full trajectory", corridor or 0
            )
        except ValueError as exc:
            rejected[str(exc)] += 1
            emit(approach, "rejected", "Rejected: " + str(exc), corridor or 0, str(exc))
        checkpoint()
        return accepted

    try:
        if s.get("hasOil", True):
            # Conventional sections remain a separately identified baseline.
            baseline_limit = (
                min(60, max(6, settings["maxEvaluations"] // 2))
                if settings["method"] == "autonomous"
                else settings["maxEvaluations"]
            )
            headings = []
            for body in s["oilPatches"]:
                center = body["center"]
                azi = degrees(
                    atan2(center["east"] - rig["east"], center["north"] - rig["north"])
                )
                headings.extend(azi + turn for turn in (0, -15, 15, -30, 30))
            trials = [
                (rate, azi, kick, inc, bias)
                for bias in (0, -15, 15)
                for azi in headings
                for rate in (
                    settings["maxDlsDegPer100Ft"] * 0.7,
                    settings["maxDlsDegPer100Ft"],
                )
                for kick, inc in (
                    (300, 15),
                    (500, 30),
                    (500, 45),
                    (300, 55),
                    (1000, 20),
                )
            ]
            trials = list(conventional_entry_trials(s, rig, settings)) + trials
            for rate, azi, kick, inc, bias in list(spread_conventional_trials(trials))[
                :baseline_limit
            ]:
                checkpoint()
                result = directional_profile(s, rig, rate, azi, kick, inc, bias)
                if result is None:
                    evaluated += 1
                    rejected["conventional_landing_or_scope"] += 1
                    continue
                points, kop, heel_md = result
                approach = [p for p in points if p["md"] <= heel_md + 1e-7]
                record(approach, "traditional")
            if settings["method"] == "autonomous":
                emit(None, "reference", "Choosing 3D reservoir entry poses")
                goals = targets(s, settings, rig, checkpoint)
                reference_attempts = 1 if goals else 0

                def progress(stats):
                    motion_stats.update(stats)
                    checkpoint(stats["expanded"])

                def solution(motions, goal_index, stats):
                    motion_stats.update(stats)
                    approach = motion_stations(
                        s, motions, min(3.048, s["planner"]["sampleStepM"])
                    )
                    return record(approach, "autonomous")

                def branch(motions, stats):
                    if motions:
                        emit(
                            motion_stations(s, motions, 20),
                            "reference",
                            "Exploring curvature-limited 3D branches",
                        )

                motion_stats.update(
                    hybrid_search(s, rig, goals, settings, solution, progress, branch)
                )
                expanded = motion_stats["expanded"]
                active_expanded = 0
                exhausted = motion_stats["exhausted"]
                if exhausted:
                    reference_rejections["state_budget"] += 1
    except BudgetReached as exc:
        exhausted = True
        reference_rejections[str(exc)] += 1
    if motion_stats:
        expanded = motion_stats.get("expanded", expanded)
    if evaluated >= settings["maxEvaluations"]:
        exhausted = True
        if not reference_rejections:
            reference_rejections["evaluation_budget"] += 1
    references = int(any(r["parameters"]["method"] == "autonomous" for r in candidates))
    alternatives, winners, maximum = choose(candidates, settings)
    from ..midland_review import review_route

    for route in alternatives:
        emit(None, "smoothed", "Checking selected routes")
        if on_progress:
            on_progress(evaluated, candidates)
        route["review"], route["calculations"] = review_route(
            s, route, candidates, settings
        )
    missing = {
        k: "No feasible trajectory found within the configured constraints and budget."
        for k in ("simple", "lowestCost", "maxContact")
        if k not in winners
    }
    if settings["method"] == "autonomous" and not any(
        r["parameters"]["method"] == "autonomous" for r in candidates
    ):
        missing["autonomous"] = (
            "No autonomous trajectory passed validation within the search budget; available objectives use the feasible conventional candidates."
        )
    return dict(
        scenarioId=s["id"],
        units="m",
        rig=rig,
        alternatives=alternatives,
        winners=winners,
        targetComparisons=summarize_targets(s, candidates, winners),
        diagnostics=dict(
            candidateCount=evaluated,
            feasibleCount=len(candidates),
            rejectedByReason=dict(rejected),
        ),
        warnings=[
            "Best feasible solutions discovered within the configured search space and budget; global optimality is not established.",
            "Costs are modeled CU, not real-world monetary estimates.",
        ],
        optimization=dict(
            settings=settings,
            searchAlgorithm=(
                "hybrid_astar_3d"
                if settings["method"] == "autonomous"
                else "traditional"
            ),
            generatedMotions=motion_stats.get("generated", 0),
            rejectedMotions=dict(motion_stats.get("rejected", {})),
            terminalConnections=motion_stats.get("connections", 0),
            goalPoses=motion_stats.get("goals", 0),
            discoveredLandings=motion_stats.get("freeLandings", 0),
            maxContactM=maximum,
            requiredContactM=settings["contactFraction"] * maximum,
            runtimeS=monotonic() - start,
            referenceCount=references,
            referenceAttempts=reference_attempts,
            referenceRejections=dict(reference_rejections),
            smoothingAttempts=attempts,
            expandedNodes=expanded,
            budgetExhausted=exhausted,
            unavailable=missing,
            pareto=pareto(candidates, settings["contactToleranceM"]),
            paths=artifacts,
        ),
    )
