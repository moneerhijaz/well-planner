# User-requested behavior

- Remove the masthead, visible product name, and promotional text.
- Generate new procedural geology on refresh.
- Provide **Randomize formation data**, clearing existing plans and playback.
- Use independent rock-boundary fields: distinct elevations, relief, orientations, wavelengths, and spatially varying thickness, with nonintersecting boundaries.
- Distinguish soft, medium-hard, hard and very-hard rock visually and in cost calculations.
- Allow rig placement over the entire terrain footprint, including numeric positioning; follow actual local surface elevation.
- Render selected routes as a single stroke without the overlapping circular glow.
- Provide **Calculations & decisions** for complete selected-route integration/curvature records, geometry formulas, candidate constraint branches, rejection reasons, and rankings.
- Keep surface obstruction **Heatmap** separate from **Layer scan**.
- Hide rock meshes in heatmap mode; red indicates very-hard rock on a vertical descent to reservoir depth. Clear columns are green.
- Preserve the depth slider under Layer scan.
- Use fixed unlit colors and opaque rock bodies/sections to prevent camera-angle color blending.
- Put Generate trajectories above Planning objective.
- Disable and gray all three objectives until a plan is ready; disable again after inputs or formations change.
- Keep the service available over the LAN through port 5173.
- Match objective-toggle colors and selected table-row colors to the rendered route; preserve gray disabled controls before planning.
- Render each formation as a closed coherent volume with top, bottom and four walls, not independent lines or two-sided panels. Add grass/dirt/sand surface cover and an explicit cutaway view.


## Current Midland / UPDATE2 behavior (supersedes earlier UI requirements)

- Combined Plan and Geology sidebar; no tabs, objective selector or scenario switcher. Direct rig dragging preserves the camera.
- Conventional baseline plus genuine heading-state 3D A* over material costs, followed by corridor-constrained circular-arc construction and free-control refinement.
- Three comparisons: Simple path, Lowest-cost full lateral and Maximum contact. Cost eligibility defaults to 95% of greatest validated contact; shared winners are allowed.
- Complete laterals with explicit stop reasons, actual union-of-oil contact and separate material/steering/total costs.
- Configurable engineering/search limits and penalty weights; independent route/reference/smoothed/corridor/rejection visibility and live search artifacts.
- Pareto tradeoff, detailed phase/interval review, rejection diagnostics and fine-resolution numerical validation. Bounded search results are not described as globally optimal.


## Full 3D autonomous planning

- Replaced active autonomous grid search and post-smoothing with a shared 3D Hybrid A* motion tree carrying continuous position, inclination/azimuth and bend history.
- Curvature-limited straight/circular movements explore arbitrary 3D bend planes; feasible biarc terminal expansions preserve landing position and tangent.
- Multiple entry guides and newly discovered oil-entry poses compete using full-well validation and existing cost/contact objectives.
- Live search branches and motion/connection diagnostics replace the old reference/corridor UI. Conventional planning, geology and camera-preserving rig dragging remain.

## Alternative naming and contact presentation

- Conventional baseline (blue), Minimum cost (near-max contact) (green), Maximum reservoir contact (orange); live legend matches the rendered paths.
- Distinguish total wellbore reservoir contact from productive lateral contact and approach/landing contact. Keep total contact as the stated optimization measure.
- Replace smooth oil outlines with rounded overall, irregular angular polygons shared by rendering and contact calculations.

## Fair near-side/far-side reservoir entries

- Generate both ends of each reservoir crossing, with symmetric headings around the rig bearing and reservoir axis.
- Preserve nearby, maximum-contact and economical entry pairs before adding diverse targets; try the nearer member first.
- Allocate search effort using feasible approach-plus-lateral cost estimates. Choose final winners using validated full-well cost/contact, without forcing either side to win.
