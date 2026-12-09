# Autonomous steering envelope

The search previously bounded local dogleg severity but not route-wide winding.
A prohibited-slab regression could pass with about 356 degrees of total bending
and an upward approach. Limiting local curvature alone did not prevent that.

The active continuous-pose search now applies these additional **application
planning assumptions**, not universal industry or equipment ratings:

- At most 180 degrees of integrated bending before the lateral.
- At most 180 degrees of accumulated absolute azimuth change, measured once
  inclination exceeds 10 degrees so the vertical azimuth singularity is ignored.
- At most 360 degrees of accumulated changes between successive bend-plane
  normals, including across holds. This permits useful S-shaped corrections but
  rejects repeated alternating turns. It is not a calibrated toolface slew model.
- Steering sections with more than 1 degree of bending last at least 30.48 m
  (100 ft). Smaller terminal corrections are exempt.
- No upward approach outside the reservoir. Within the reservoir, inclination
  may reach 105 degrees to support up-dip landing. The existing lateral/window
  and maximum dogleg constraints still apply.

Incremental checks apply to every search motion and both arcs of a terminal
connection. Entry-ranking estimates use the same checks; an invalid connection
has infinite estimated cost rather than a partial/zero estimate. Fine survey
validation independently rechecks whole-approach winding and inclination.

The state key retains binned steering-budget consumption so paths with different
remaining budgets are not all collapsed into one pose. Continuing the existing
bend plane is an explicit action alongside straight holds and 3D steering.
Uninflated geometric-distance guidance replaces the previous 2.5x heuristic,
allowing earlier detours rather than chasing a target and recovering late.
Conventional profiles, contact objectives, material costs and lateral termination
remain unchanged. The search remains bounded and does not prove global optimality.

The review displays these assumptions. A route passing them is not a complete
field-feasibility result: BHA capability, torque/drag, casing, hydraulics and
formation-specific limits are not modeled.

## Engineering basis

The ISCWSA *Introduction to Wellbore Positioning*, section 24, explains that
unnecessary trajectory undulations and variable dogleg severity contribute to
casing-running problems and drillpipe stress. It does not prescribe the numeric
policy limits above:
https://www.iscwsa.net/media/files/page/f1c1e97e/introduction-to-wellbore-positioning-ebook-v9-10-2017.pdf

SLB's dynamic-survey case study describes steering adjustments to reduce dogleg
severity and produce smoother well trajectories:
https://www.slb.com/resource-library/case-study-with-navigation/dr/trulink-tortuosity-middle-east-cs

## Regression coverage

Tests reject low-curvature full rotations, horizontal winding, short meaningful
steering commands and repeated reversals. They retain a smooth spatial build and
hold, independent survey reconciliation, economic avoidance, and a genuine
out-of-plane detour around a prohibited slab. The landing-discovery fixture uses a shallow guide and
a larger state allowance because less greedy exploration reaches landings later;
its unsampled-landing requirement remains intact.
