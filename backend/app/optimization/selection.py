"""Selection uses full continuous-well costs and a near-maximum contact floor."""


def choose(candidates, settings):
    if not candidates:
        return [], {}, 0.0
    maximum = max(r["metrics"]["reservoirContactM"] for r in candidates)
    tolerance = settings["contactToleranceM"]
    highest = [
        r
        for r in candidates
        if r["metrics"]["reservoirContactM"] >= maximum - tolerance
    ]
    contact = min(highest, key=lambda r: (r["metrics"]["costCU"], r["id"]))
    eligible = [
        r
        for r in candidates
        if r["metrics"]["reservoirContactM"] + tolerance
        >= settings["contactFraction"] * maximum
    ]
    cost = min(
        eligible,
        key=lambda r: (
            r["metrics"]["costCU"],
            -r["metrics"]["reservoirContactM"],
            r["id"],
        ),
    )
    traditional = [
        r for r in candidates if r["parameters"].get("method") == "traditional"
    ]
    winners = {}
    if traditional:
        simple = min(
            traditional,
            key=lambda r: (
                r["metrics"]["directionChanges"],
                round(r["metrics"]["cumulativeCurvatureDeg"], 1),
                r["metrics"].get("squaredCurvaturePerM", 0),
                -r["metrics"]["reservoirContactM"],
                r["metrics"]["costCU"],
                r["id"],
            ),
        )
        winners["simple"] = simple["id"]
    winners.update(lowestCost=cost["id"], maxContact=contact["id"])
    for route in candidates:
        route["metrics"]["contactOfMaximumPercent"] = (
            100 * route["metrics"]["reservoirContactM"] / maximum
        )
    by_id = {r["id"]: r for r in candidates}
    return (
        [
            dict(by_id[id], categories=[k for k, v in winners.items() if v == id])
            for id in dict.fromkeys(winners.values())
        ],
        winners,
        maximum,
    )


def pareto(candidates, tolerance):
    return [
        dict(
            id=r["id"],
            costCU=r["metrics"]["costCU"],
            contactM=r["metrics"]["reservoirContactM"],
            method=r["parameters"]["method"],
            frontier=not any(
                o["metrics"]["costCU"] <= r["metrics"]["costCU"]
                and o["metrics"]["reservoirContactM"]
                >= r["metrics"]["reservoirContactM"]
                and (
                    o["metrics"]["costCU"] < r["metrics"]["costCU"] - 1e-8
                    or o["metrics"]["reservoirContactM"]
                    > r["metrics"]["reservoirContactM"] + tolerance
                )
                for o in candidates
            ),
        )
        for r in candidates
    ]
