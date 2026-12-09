Modify my existing 3D directional oil drilling simulation to implement a more sophisticated, autonomous trajectory planning and optimization system. Preserve the existing terrain generation, geological formations, oil bodies, material-specific drilling costs, visualization, survey calculations, and numerical validation wherever possible.

## 1. Implement two trajectory planning methods

### Traditional Well Planning

Generate conventional directional drilling trajectories using standard geometric sections, including vertical, build, hold, landing, and lateral sections.

This method should serve as the baseline against which autonomous 3D path planning is evaluated. Prioritize simple, physically feasible trajectories with minimal unnecessary steering.

### Autonomous 3D Path Planning

Implement a genuine 3D pathfinding algorithm operating within the geological environment.

- Represent the underground environment as a three-dimensional, spatially varying drilling cost field.
- Use A*, Dijkstra, or another appropriate cost-aware pathfinding algorithm to discover economically advantageous routes.
- Allow the algorithm to independently discover routes around expensive geological formations rather than relying on predefined detour patterns.
- Consider alternative landing positions, headings, kickoff depths, and reservoir entry angles.
- Incorporate approximate directional constraints into the initial search to avoid generating obviously undrillable paths.
- Distinguish expensive but drillable formations from genuinely prohibited regions.
- Do not restrict the number or arrangement of curves to predefined trajectory templates.

## 2. Implement a two-stage path planning architecture

Separate global pathfinding from physical trajectory construction.

**Stage 1: Global reference path generation**

Generate promising low-cost reference paths through the 3D geological environment. These reference paths do not need to satisfy every continuous curvature constraint initially.

**Stage 2: Continuous trajectory smoothing and optimization**

Convert each reference path into a smooth, physically feasible drilling trajectory using constrained B-splines, circular arcs, numerical trajectory optimization, or another suitable method.

The smoothing algorithm must not be required to pass through every reference waypoint exactly. Instead, establish a configurable three-dimensional deviation corridor around the reference path.

Allow the smoother to:

- Deviate from the reference path when necessary.
- Begin turning earlier or later.
- Adjust inclination and azimuth.
- Replace sharp corners with gradual curves.
- Modify kickoff and landing positions within permissible bounds.
- Expand the deviation corridor when necessary and permitted.
- Optimize the actual drilling cost of the resulting continuous trajectory.

Enforce all configured drilling constraints, including maximum dogleg severity, minimum curvature radius, initial drilling orientation, terrain clearance, prohibited regions, and valid reservoir landing orientation.

Use the existing maximum dogleg severity of 8°/100 ft as the default unless the user changes it.

If a reference path cannot be converted into a feasible drilling trajectory, attempt local refinement and permissible corridor expansion. If it remains infeasible, reject it and evaluate the next promising reference path.

Use a k-shortest-paths algorithm or another diverse-route generation strategy to discover meaningful alternatives.

Do not automatically accept the first successfully smoothed trajectory. Smoothing can change the original cost ranking. Evaluate multiple feasible alternatives and rank them using their final continuous trajectory costs.

## 3. Implement three trajectory alternatives

Display the following three alternatives for comparison.

### A. Simple Path

Generate a conventional, physically feasible directional drilling trajectory with minimal steering complexity.

- Avoid unnecessary geological detours.
- Use conventional geometric drilling sections.
- Extend the lateral to its maximum feasible reservoir contact.
- Use this trajectory as the baseline for evaluating the advantages of more sophisticated path planning.
- If the simple trajectory is infeasible, report this rather than violating drilling constraints.

### B. Lowest-Cost Full Lateral

Redesign the current lowest-cost objective.

The existing implementation prematurely terminates the lateral after achieving the minimum 1,000 ft of oil contact. Remove this behavior from the lowest-cost full-lateral objective.

Instead, generate complete candidate trajectories and extend each lateral to its maximum feasible continuous reservoir contact, subject to geological boundaries and legitimate engineering constraints.

Calculate the total drilling cost of the entire well, including:

- Vertical section.
- Initial build.
- Approach and steering sections.
- Geological avoidance detours.
- Landing section.
- Complete lateral section.

Do not simply find the cheapest approach to the reservoir and then append a lateral. Optimize the approach and lateral together because landing position, entry angle, geological exposure, and achievable lateral length all influence the total well cost.

First, determine the maximum achievable reservoir contact across all validated candidate trajectories.

Define a configurable minimum contact threshold as a percentage of this maximum, defaulting to 95%.

For example, if the maximum achievable reservoir contact is 4,000 ft, the lowest-cost candidate must achieve at least 3,800 ft of reservoir contact.

Among all candidates satisfying this requirement, select the trajectory with the lowest total drilling cost.

Mathematically:

Minimize C_total(trajectory)

Subject to:

L_contact(trajectory) ≥ α × L_max

Where:

- C_total is the total cost of the complete drilling trajectory.
- L_contact is the actual reservoir contact.
- L_max is the greatest reservoir contact found among validated candidates.
- α is the configurable contact requirement, defaulting to 0.95.

Allow the user to adjust this percentage up to 100%.

Do not substitute cost per foot of reservoir contact for total drilling cost. Cost per contact foot should remain a reported secondary metric.

### C. Maximum Contact

Find the physically feasible trajectory that achieves the greatest reservoir contact, regardless of total drilling cost.

Use lower total cost as the tiebreaker when multiple candidates achieve equivalent contact within a defined numerical tolerance.

Optimize landing position, azimuth, approach geometry, and lateral direction to maximize achievable reservoir contact.

Do not artificially force the lowest-cost and maximum-contact trajectories to be different. If the same trajectory satisfies both objectives, report it as the winner of both.

## 4. Correct lateral termination behavior

For all three trajectory alternatives, do not arbitrarily terminate drilling after achieving minimum reservoir contact.

Continue the lateral until a legitimate termination condition occurs:

- Reservoir footprint boundary.
- Oil-bearing geological window boundary.
- Maximum permitted lateral length.
- Prohibited geological region.
- Physical drilling constraint.
- Other explicitly configured engineering limitation.

Retain the existing maximum lateral length as a configurable constraint.

Ensure that reservoir contact is calculated from actual trajectory intersections with oil-bearing volumes, rather than assuming the entire lateral is productive.

Avoid double-counting overlapping oil bodies.

Report the exact reason why each lateral terminated.

## 5. Improve the drilling cost model

Retain the existing material-specific drilling cost calculations, but add configurable penalties for steering complexity and wellbore tortuosity.

Consider:

- Total drilling distance.
- Material-specific drilling cost.
- Cumulative curvature.
- Squared curvature integrated over measured depth.
- Excessive directional changes.
- Geological obstacle exposure.

Do not impose an arbitrary maximum number of curves. Allow complex trajectories when their overall economic benefit justifies the additional steering.

Maintain maximum dogleg severity as a hard constraint rather than merely a cost penalty.

Keep material cost, steering penalties, and total modeled cost separately visible. Clearly distinguish simulated cost units from real-world monetary estimates.

## 6. Visualization and user interface

Provide controls for:

- Traditional versus autonomous 3D planning.
- Maximum dogleg severity.
- Minimum percentage of maximum achievable reservoir contact.
- Maximum lateral length.
- Pathfinding spatial resolution.
- Reference path deviation corridor.
- Maximum candidate evaluations or computational budget.
- Curvature and tortuosity penalty weights.

Allow users to visualize:

- Raw reference paths.
- Smoothed drilling trajectories.
- Deviation corridors.
- Rejected candidate paths.
- Geological formations and expensive rock.
- Simple path.
- Lowest-cost full-lateral path.
- Maximum-contact path.

Use distinct colors and allow each trajectory to be independently toggled.

Show the actual planning process as candidates are generated, refined, validated, and ranked, rather than merely displaying the final trajectory.

## 7. Comparative performance metrics

For each selected trajectory, display:

- Total modeled drilling cost.
- Material drilling cost.
- Steering penalty.
- Cost per foot of reservoir contact.
- Total measured depth.
- True vertical depth.
- Approach length.
- Lateral length.
- Reservoir contact length.
- Percentage of maximum achievable reservoir contact.
- Percentage of lateral inside the reservoir.
- Maximum dogleg severity.
- Cumulative curvature.
- Expensive geological material exposure.
- Computational runtime.
- Lateral termination reason.

Also generate a Pareto frontier showing the trade-off between total drilling cost and reservoir contact.

## 8. Validation and optimization integrity

Preserve and expand the existing numerical validation system.

Validate the final smoothed trajectories rather than relying on the feasibility of their original reference paths.

Check curvature, geological intersections, terrain clearance, landing orientation, reservoir contact, material footage, and cost integration at sufficiently fine resolution.

Perform convergence checks at finer sampling resolutions.

Report the number of reference paths generated, smoothing attempts, feasible trajectories, rejected trajectories, rejection reasons, and final optimization results.

Do not claim global optimality unless it can be mathematically established. Otherwise, describe the selected trajectory as the best feasible solution discovered within the configured search space and computational budget.

Add automated tests covering straight trajectories, curvature-limited turns, expensive geological obstacles, infeasible routes, overlapping oil bodies, lateral termination, and the near-maximum-contact cost optimization objective.

## 9. Implementation requirements

Inspect the existing codebase before making modifications. Reuse working components and maintain compatibility with the current simulation.

Implement functional algorithms, not placeholder logic, predetermined demonstrations, fabricated metrics, or hardcoded winning trajectories.

Keep the pathfinding, smoothing, physical validation, cost calculation, and candidate selection systems modular so that alternative algorithms can be introduced and benchmarked independently.

The ultimate goal is to create an autonomous geological cost-aware 3D directional drilling planner that discovers, constructs, and evaluates physically feasible trajectories, while providing a conventional drilling baseline for scientific and engineering comparison.