"""Traceable explanations and reconciliation of the returned Midland geometry."""

from math import atan2, degrees, hypot

from .midland import (
    direction,
    FT,
    material_segments,
    minimum_curvature,
    zone_length,
    evaluate,
    surface_depth,
)


def review_route(s, route, candidates, settings=None):
    points, metrics = route["points"], route["metrics"]
    steps, records, curvature = [], [], []
    cumulative_cost = cumulative_contact = 0.0
    reconstructed_error = 0.0
    refined = [points[0]]
    last_heading = (
        points[0]["azimuthDeg"] if points[0]["inclinationDeg"] >= 10 else None
    )
    for i, (a, b) in enumerate(zip(points, points[1:]), 1):
        ds = b["md"] - a["md"]
        delta, beta = minimum_curvature(
            ds,
            a["inclinationDeg"],
            a["azimuthDeg"],
            b["inclinationDeg"],
            b["azimuthDeg"],
        )
        reconstructed_error = max(
            reconstructed_error,
            sum(
                (a[k] + d - b[k]) ** 2
                for k, d in zip(("east", "north", "depth"), delta)
            )
            ** 0.5,
        )
        u, v = direction(a["inclinationDeg"], a["azimuthDeg"]), direction(
            b["inclinationDeg"], b["azimuthDeg"]
        )
        tangent = [x + y for x, y in zip(u, v)]
        inc = degrees(atan2(hypot(tangent[0], tangent[1]), tangent[2]))
        azi = degrees(atan2(tangent[0], tangent[1])) % 360
        delta, _ = minimum_curvature(
            ds / 2, a["inclinationDeg"], a["azimuthDeg"], inc, azi
        )
        mid = dict(
            b, **{k: a[k] + d for k, d in zip(("east", "north", "depth"), delta)}
        )
        mid.update(md=a["md"] + ds / 2, inclinationDeg=inc, azimuthDeg=azi)
        refined.extend((mid, b))
        if not steps or steps[-1]["phase"] != b["phase"]:
            steps.append(
                dict(
                    phase=b["phase"],
                    mdStartM=a["md"],
                    mdEndM=b["md"],
                    tvdStartM=a["depth"],
                    tvdEndM=b["depth"],
                    incStartDeg=a["inclinationDeg"],
                    incEndDeg=b["inclinationDeg"],
                    azimuthDeg=b["azimuthDeg"],
                    azimuthTravelDeg=0.0,
                    lengthM=0.0,
                    costCU=0.0,
                    hardRockM=0.0,
                    contactM=0.0,
                    maxDlsDegPer100Ft=0.0,
                )
            )
        step = steps[-1]
        step.update(mdEndM=b["md"], tvdEndM=b["depth"], incEndDeg=b["inclinationDeg"])
        # Match the planner's heading budget: azimuth is unstable near vertical.
        if b["inclinationDeg"] >= 10:
            if last_heading is not None:
                step["azimuthTravelDeg"] += abs(
                    (b["azimuthDeg"] - last_heading + 180) % 360 - 180
                )
            last_heading = b["azimuthDeg"]
        step["lengthM"] += ds
        step["maxDlsDegPer100Ft"] = max(step["maxDlsDegPer100Ft"], b["dlsDegPer100Ft"])
        for start, end, (material, rate) in material_segments(s, a, b):
            length = end["md"] - start["md"]
            cost = length * rate
            contact = (
                zone_length(s, start, end)
                if b["phase"] == "lateral" or s["planner"].get("countApproachContact")
                else 0.0
            )
            cumulative_cost += cost
            cumulative_contact += contact
            step["costCU"] += cost
            step["contactM"] += contact
            step["hardRockM"] += length if material == "hardRock" else 0
            records.append(
                dict(
                    index=len(records),
                    **{k: (start[k] + end[k]) / 2 for k in ("east", "north", "depth")},
                    ds=length,
                    md=end["md"],
                    material=material,
                    rate=rate,
                    cost=cost,
                    cumulativeCost=cumulative_cost,
                    contact=contact,
                    cumulativeContact=cumulative_contact,
                )
            )
        curvature.append(
            dict(
                station=i,
                md=b["md"],
                incomingLength=ds,
                outgoingLength=(
                    points[i + 1]["md"] - b["md"] if i + 1 < len(points) else ds
                ),
                angleDeg=b["dlsDegPer100Ft"] * ds / 30.48,
                dls=b["dlsDegPer100Ft"] * 30 / 30.48,
            )
        )
    first_build = True
    for step in steps:
        if step["phase"] == "vertical":
            reason = (
                "Start the build earlier to balance the extra vertical displacement of the longer rock-detour hold while preserving the landing depth."
                if route.get("steering")
                else "Follow a vertical section from the local ground to this candidate's sampled kickoff, not a prescribed casing depth."
            )
        elif step["phase"] == "build":
            reason = (
                "Build inclination gradually to the inclined hold, creating horizontal departure before the landing."
                if first_build
                else "Build from the hold inclination into the target's regional dip. The circular radius follows the candidate build rate, without a sharp corner."
            )
            first_build = False
        elif step["phase"] == "hold":
            reason = (
                f"Hold inclination while turning around {route['steering']['bodyId']}, then return to the original heading. The longer hold and earlier kickoff preserve the landing; the detour was retained only after an equal-contact cost comparison."
                if route.get("steering")
                else "Hold inclination and azimuth toward the landing. This is the direct-approach candidate; tested detours are compared separately."
            )
        else:
            reason = (
                "Follow a straight lateral at the regional target dip. Stop at the 7,500-ft length cap."
                if metrics["lateralLengthM"] >= 7500 * FT - 0.01
                else "Follow a straight lateral at the regional target dip. Stop one foot before the first detected oil-footprint or target-window exit."
            )
        if (
            step["phase"] == "lateral"
            and route["parameters"].get("lateralStopReason") == "scope"
        ):
            reason = "Stop at this candidate's chosen lateral scope. Minimum-contact, half-length and full-contact laterals are compared explicitly; this stop is not a rock or oil boundary."
        if route["parameters"].get("method") == "autonomous":
            reason = {
                "vertical": "Begin at the actual terrain elevation with a vertical drill tangent; hold vertical until the search chooses to turn.",
                "approach": "Follow a straight drilling motion selected by the 3D pose search, preserving the tangent from the preceding turn.",
                "build": "Follow a three-dimensional circular drilling motion selected during the search. Its radius enforces the dogleg limit before expansion; position and tangent remain continuous without post-search smoothing.",
                "landing": "Finish the approach tangent to the chosen reservoir entry inclination and azimuth, with no sharp junction into the lateral.",
                "lateral": "Continue to the first legitimate termination: "
                + route["parameters"]
                .get("lateralStopReason", "boundary")
                .replace("_", " "),
            }.get(step["phase"], reason)
        elif step["phase"] == "lateral" and route["parameters"].get("method"):
            reason = (
                "Extend the conventional lateral to its first legitimate termination: "
                + route["parameters"]["lateralStopReason"].replace("_", " ")
            )
        step["reason"] = reason
    fine, _ = evaluate(s, refined, metrics["kopM"], metrics["heelMdM"])
    steering_difference = 0.0
    if settings:
        from .optimization.trajectory import steering_cost

        steering_difference = abs(
            steering_cost(refined, settings)[0] - metrics["steeringPenaltyCU"]
        )
    rate_by_name = {l["id"]: l["costRate"] for l in s["layers"]}
    rate_by_name["hardRock"] = s["hardRock"]["costRate"]
    materials = [
        dict(
            name=name,
            lengthM=length,
            rateCUPerM=rate_by_name[name],
            costCU=length * rate_by_name[name],
        )
        for name, length in route["materialLengthsM"].items()
        if length > 1e-8
    ]
    efficiency = lambda r: r["metrics"]["costCU"] / r["metrics"]["reservoirContactM"]
    dominated = any(
        c["metrics"]["costCU"] <= metrics["costCU"]
        and c["metrics"]["reservoirContactM"] >= metrics["reservoirContactM"]
        and (
            c["metrics"]["costCU"] < metrics["costCU"] - 1e-8
            or c["metrics"]["reservoirContactM"] > metrics["reservoirContactM"] + 1e-8
        )
        for c in candidates
    )
    return dict(
        halfStepSteeringDifferenceCU=steering_difference,
        halfStepTotalDifferenceCU=abs(
            fine["costCU"] - metrics.get("materialCostCU", metrics["costCU"])
        )
        + steering_difference,
        steps=steps,
        materials=materials,
        costRank=1
        + sum(c["metrics"]["costCU"] < metrics["costCU"] - 1e-8 for c in candidates),
        efficiencyRank=1
        + sum(efficiency(c) < efficiency(route) - 1e-9 for c in candidates),
        contactRank=1
        + sum(
            c["metrics"]["reservoirContactM"] > metrics["reservoirContactM"] + 1e-8
            for c in candidates
        ),
        dominated=dominated,
        feasibleCount=len(candidates),
        maxSurveyStepM=max(b["md"] - a["md"] for a, b in zip(points, points[1:])),
        halfStepCostDifferenceCU=abs(
            fine["costCU"] - metrics.get("materialCostCU", metrics["costCU"])
        ),
        halfStepContactDifferenceM=abs(
            fine["reservoirContactM"] - metrics["reservoirContactM"]
        ),
        reconstructionErrorM=reconstructed_error,
        materialBalanceM=abs(sum(route["materialLengthsM"].values()) - metrics["mdM"]),
        costBalanceCU=abs(
            sum(m["costCU"] for m in materials)
            - metrics.get("materialCostCU", metrics["costCU"])
        ),
        minGroundClearanceM=min(
            p["depth"] - surface_depth(s, p["east"], p["north"]) for p in points
        ),
        kickoffMdM=metrics["kopM"] - points[0]["depth"],
        wellheadTvdM=points[0]["depth"],
    ), dict(integration=records, curvature=curvature)
