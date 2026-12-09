"""Reject winding without removing genuine spatial drilling motions."""

from math import pi, radians
import pytest
from app.optimization.drillability import Steering, extend, validate_survey
from app.optimization.motion import Motion, stations
from test_optimization import flat_field


def test_full_rotation_is_rejected_even_below_dogleg_limit():
    s = flat_field()
    loop = Motion((0, 0, 0), (0, 0, 1), (1, 0, 0), 0.001, 2 * pi / 0.001)
    with pytest.raises(ValueError, match="upward_approach|total_turn_limit"):
        extend(s, Steering(), loop)
    with pytest.raises(ValueError, match="upward_approach|total_turn_limit"):
        validate_survey(s, stations(s, [loop]))


def test_plan_view_winding_is_rejected_without_upward_travel():
    s = flat_field()
    arc = Motion((0, 0, 1500), (1, 0, 0), (0, 1, 0), 0.001, radians(175) / 0.001)
    state = extend(s, Steering(heading=pi / 2), arc)
    p, t = arc.end
    continued = Motion(p, t, (-t[1], t[0], 0), 0.001, radians(10) / 0.001)
    with pytest.raises(ValueError, match="heading_winding_limit"):
        extend(
            s,
            Steering(heading_travel=state.heading_travel, heading=state.heading),
            continued,
        )


def test_build_hold_and_spatial_bend_remain_possible():
    s = flat_field()
    bend = Motion((0, 0, 0), (0, 0, 1), (2**-0.5, 2**-0.5, 0), 0.001, pi / 2 / 0.001)
    p, t = bend.end
    hold = Motion(p, t, (0, 0, 0), 0, 300)
    state = extend(s, extend(s, Steering(), bend), hold)
    independent = validate_survey(s, stations(s, [bend, hold]))
    assert state.turn == pytest.approx(pi / 2)
    assert independent.turn == pytest.approx(state.turn, abs=1e-6)
    assert state.heading_travel < 1e-8


def test_short_commands_and_repeated_reversals_are_rejected():
    s = flat_field()
    with pytest.raises(ValueError, match="short_steering_section"):
        extend(s, Steering(), Motion((0, 0, 0), (0, 0, 1), (1, 0, 0), 0.004, 20))
    state = Steering()
    p, t = (0, 0, 0), (0, 0, 1)
    for sign in (1, -1, 1):
        bend = (sign * t[2], 0, -sign * t[0])
        motion = Motion(p, t, bend, 0.001, 40)
        state = extend(s, state, motion)
        p, t = motion.end
    motion = Motion(p, t, (-t[2], 0, t[0]), 0.001, 40)
    with pytest.raises(ValueError, match="steering_plane_limit"):
        extend(s, state, motion)


def test_updip_requires_reservoir_and_respects_inclusive_inclination_limit():
    from app.midland import direction

    s = flat_field()
    s["reservoir"]["depth"] = [0, 3000]
    s["oilPatches"][0].update(
        center={"east": 0, "north": 0, "depth": 1500},
        radii={"east": 2200, "north": 2200, "depth": 1500},
        amplitude=0,
    )
    motion = Motion((0, 0, 1500), direction(105, 90), (0, 0, 0), 0, 40)
    extend(s, Steering(), motion)
    with pytest.raises(ValueError, match="upward_approach"):
        extend(
            s, Steering(), Motion(motion.origin, direction(106, 90), (0, 0, 0), 0, 40)
        )
    s["oilPatches"] = []
    with pytest.raises(ValueError, match="upward_approach"):
        extend(s, Steering(), motion)
