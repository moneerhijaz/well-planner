import json
from pathlib import Path


def load_scenario():
    return json.loads((Path(__file__).parent / "data/default.json").read_text())


def inside(point, box):
    return all(
        box[key][0] <= value <= box[key][1]
        for key, value in zip(("east", "north", "depth"), point)
    )


def material(point, scenario):
    if scenario.get("terrain"):
        from .terrain import terrain_material

        return terrain_material(point, scenario)
    if inside(point, scenario["hardRock"]):
        return "hardRock", scenario["hardRock"]["costRate"]
    for layer in scenario["layers"]:
        if layer["minDepth"] <= point[2] < layer["maxDepth"]:
            return layer["id"], layer["costRate"]
    if point[2] == scenario["bounds"]["depth"][1]:
        layer = scenario["layers"][-1]
        return layer["id"], layer["costRate"]
    raise ValueError("Point outside material model")
