from math import dist
from .geometry import subsegments
from .scenario import material
from .terrain import reservoir_contains


def integrate(points, scenario):
    lengths = {layer["id"]: 0.0 for layer in scenario["layers"]}
    lengths["hardRock"] = 0.0
    length = cost = contact = 0.0
    for midpoint, ds in subsegments(points, scenario["planner"]["sampleStepM"]):
        name, rate = material(midpoint, scenario)
        lengths[name] += ds
        length += ds
        cost += ds * rate
        contact += ds * reservoir_contains(midpoint, scenario)
    return {
        "lengthM": length,
        "mdM": length,
        "tvdM": points[-1][2],
        "horizontalDisplacementM": dist(points[0][:2], points[-1][:2]),
        "costCU": cost,
        "hardRockM": lengths["hardRock"],
        "hardRockFraction": lengths["hardRock"] / length if length else 0,
        "reservoirContactM": contact,
    }, lengths
