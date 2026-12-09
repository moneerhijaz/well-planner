from math import atan2, cos, hypot, pi, sin
import pytest
from app.midland import scenario, footprint_radius, footprint_residual
from app.models import ScenarioResponse


def test_irregular_oil_outline_matches_straight_polygon_edges():
    s = scenario()
    ScenarioResponse.model_validate(s)
    body = s["oilPatches"][0]
    count = body["outlineSegments"]
    assert count == 32
    rotation = body["azimuthDeg"] * pi / 180
    vertices = []
    for i in range(count):
        theta = i * 2 * pi / count
        radius = footprint_radius(body, theta)
        vertices.append((radius * cos(theta), radius * sin(theta)))
    radii = [hypot(x, y) for x, y in vertices]
    assert max(radii) - min(radii) > 0.15
    for a, b in zip(vertices, vertices[1:] + vertices[:1]):
        # An edge midpoint must lie on the analytic boundary, not on a rounded
        # spline between the two rendered vertices. Check rotated world coords.
        for fraction in (0.2, 0.5, 0.8):
            x, y = (a[j] * (1 - fraction) + b[j] * fraction for j in range(2))
            assert footprint_radius(body, atan2(y, x)) == pytest.approx(
                hypot(x, y), abs=1e-12
            )

            def world(scale):
                e, n = (
                    x * scale * body["radii"]["east"],
                    y * scale * body["radii"]["north"],
                )
                return (
                    body["center"]["east"] + cos(rotation) * e - sin(rotation) * n,
                    body["center"]["north"] + sin(rotation) * e + cos(rotation) * n,
                )

            assert footprint_residual(body, *world(1)) == pytest.approx(0, abs=1e-12)
            assert footprint_residual(body, *world(0.999)) < 0
            assert footprint_residual(body, *world(1.001)) > 0
    assert footprint_radius(body, -1e-9) == pytest.approx(
        footprint_radius(body, 2 * pi - 1e-9), abs=1e-12
    )


def test_oil_outline_changes_with_seed_and_keeps_legacy_shapes_supported():
    a = scenario(0)["oilPatches"][0]
    b = scenario(2)["oilPatches"][0]
    assert a == scenario(0)["oilPatches"][0]
    assert [footprint_radius(a, i * pi / 16) for i in range(32)] != [
        footprint_radius(b, i * pi / 16) for i in range(32)
    ]
    legacy = dict(a, outlineSegments=0, amplitude=0)
    assert footprint_radius(legacy, 0.37) == 1
