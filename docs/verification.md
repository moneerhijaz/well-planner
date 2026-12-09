# Verification record

Environment: Linux, Python 3.13.5, Node 20.19.2. Validation performed December 8, 2026.

- Backend: 29 pytest tests passed. Includes known segment integrals, layer boundaries, curvature, resampling, tangent alignment, default relational/reference checks, accounting, determinism, moved-rig geometry, all-rejected behavior, duplicate winners, API health/schema, invalid/nonfinite requests, unknown scenario, and request size.
- Frontend: TypeScript and Vite production build passed.
- Browser: all 10 Playwright Chromium tests passed (2.1 minutes). Covers planning, selection, playback, mobile layout, orbit/picking, WebGL fallback, errors, calculation records, decision trees, rankings, heatmap/layer scan, refresh/randomization, objective locking, and route-control color matching.
- Dependency audit: npm reported zero known vulnerabilities after updating dependencies.
- LAN: the application and proxied health endpoint responded at the configured LAN origin. Connectivity from a separate physical device was not tested.
- Terminal-browser: used the existing tmux browser session and a new application tab. Generated a plan and verified three comparison rows and a lowest-cost recommendation. That browser has WebGL disabled; the numeric fallback worked. The 3D scene was tested separately in Playwright Chromium with software rendering.
- Real desktop and mobile screenshots are in this directory. The UI was visually inspected; a mobile canvas sizing issue found during review was corrected before the final rerun.

Known limitations: no Safari/Firefox or physical mobile-device testing, no production deployment or load test, no engineering validation. Build reports the expected large Three.js bundle and upstream Zod comment-annotation warnings. Backend tests emit an upstream Starlette/AnyIO deprecation warning. These warnings do not prevent the tests or build from completing.

Original fixed-fixture performance: five pure-planner executions measured a 0.815-second median and 1.062-second maximum. Default output matches the design's approximate reference results without adjusting metrics.

Procedural tests verify independent boundary shapes and spatially varying thickness, random seed generation/replay, full-surface rig locations, and reconstruction of cost/contact/curvature from the calculation records.

## Midland addendum — December 8, 2026

Implemented `UPDATE.md` as a selectable scenario, preserving the generated demo and original fixed fixture. The new API keeps meters internally and the Midland UI converts lengths to feet and curvature to degrees/100 ft.

- Backend final run: **34 tests passed in 35.21 seconds**, with the existing Starlette/AnyIO deprecation warning. Five new tests cover straight minimum-curvature displacement, azimuth wrapping, the analytic 90-degree build/reference MD, horizon ordering, target boundaries and crossing length, material accounting, deterministic distinct objective winners, moved rigs, DLS rejection, and the scenario/planning API.
- Frontend final production build: **passed**, including TypeScript. Existing Three.js bundle-size and upstream Zod annotation warnings remain.
- Default Midland search: **27 candidates, 15 feasible, 2 distinct winners**. Nine fail bounds and three fail landing/toe window membership. The shortest winner has about 16,383.8 ft MD and cost index 15,923; lowest-cost/contact winner has about 16,410.5 ft MD and cost index 15,052. Both have 7,500 ft lateral MD entirely in the window. These are computed results, not a reused design fixture.
- Browser checks include actual backend requests, objective changes, survey table, slicing/highlighting, desktop/mobile screenshots, coordinate invalidation, invalid-pad input, scenario switching, stale requests and error recovery. See the final browser result below.
- Screenshot review corrected a clipped mobile heading and transparent-rock/path draw order. Rendering in the Midland view now runs on demand. An interrupted regression attempt revealed Vite had cached empty CSS during a formatter write; refreshing the stylesheet cache restored styling before the final run.

The two alternatives are concepts for one well. No uncertainty-aware anti-collision, offset wells, gamma-ray log, casing design, operational validation, or production forecasts were added. Material costs are midpoint approximations at no more than 10-ft intervals; window crossing integration is specific to this bounded smooth trajectory family. UI geometry samples the computed arcs without spline smoothing. Vertical exaggeration is not used. Midland playback/export are deferred; the existing demo retains them.

Final browser run: **all 14 Playwright Chromium tests passed in 2.9 minutes**, covering both new Midland tests and all 12 existing planning/formation tests. New screenshots: `midland-desktop.png` and `midland-mobile.png`, visually inspected. Existing screenshot files were restored from copies taken before regression testing to preserve the user's prior artifacts. No Firefox/Safari, physical-device, or real engineering validation is claimed.

## Oil labeling and terrain-shape follow-up

- Added a persistent Wolfcamp B oil-bearing-rock callout, a text legend, and **Show oil target** control. Oil remains a property of sedimentary rock, with a separately highlighted 60-ft drilling window.
- Added rolling scrubland, ridges/washes and nearly flat surface choices, plus seeded regeneration. The API supplies the actual terrain grid and subsurface fold parameters; the same encoded scenario ID is reconstructed for planning. Regeneration clears obsolete plans. The graded pad remains level. Terrain surface vertices carry procedural grass/scrub, sand, dirt, gravel and road colors. A closer **Surface view** exposes the relief and surface cover without vertical exaggeration.
- Backend: **35 tests passed in 32.93 seconds**, including seeded reproducibility, different shapes, pad grading, formation/window ordering and regenerated-scenario API planning. Existing upstream deprecation warning remains.
- Frontend: production build passed; existing bundle-size/Zod warnings remain. **All three Midland browser tests passed in 48.1 seconds**. After the final camera/label adjustment, the terrain/oil workflow passed again in **18.9 seconds**, exercising both camera presets. Desktop, mobile, oil-target and surface screenshots were captured; desktop, target and surface views were visually inspected.
- The original twelve browser tests were not rerun for this follow-up; the prior full-suite result above remains the regression record. The Midland browser workflow still exercises switching back to the original fixture.

## Full-surface planning and directly attached labels

This revision supersedes the fixed-pad / 27-candidate behavior recorded above.

- Rig placement now covers the complete Midland surface, including edges and corners; API validation checks local triangulated ground elevation rather than a small pad. Browser placement and API elevation use matching interpolation.
- The planner evaluates 54 smooth early-build / inclined-hold / landing-build profiles with location-dependent headings. Lateral lengths vary and are disclosed. Scenarios can be oil-free; seed 1 provides a deterministic example, seed 42 contains a target with changed dip. No-oil requests return zero candidates and alternatives.
- Labels are short and directly anchored to formation faces and features in world coordinates. The fixed screen list and all label pointer lines were removed. Anchors are staggered along the actual side faces of thin layers; they move naturally during orbit.
- Backend: **41 tests passed in 38.91 seconds**. Added checks cover full-surface corners and center, local elevation, southbound heading adaptation, inclined holds, changed dip and absent-oil API behavior. Analytic circular-build reference tests remain intact.
- Frontend: **all four Midland browser tests passed in 1.2 minutes**. The new test confirms label movement during orbit, absence of the fixed SVG label list, an actual ground click outside the old pad, numeric far-corner planning, angled holds, and no-oil rendering. Build and additional visual-check results are recorded below.

Final frontend build passed in 9.41 seconds (existing bundle/Zod warnings only). After staggering the world-space anchors along their layer faces, the full-surface / orbit / no-oil test passed again in 32.2 seconds. `midland-anchored-labels.png` captures the final seed-42 scene and was visually inspected. The running port-5173 server was checked to serve the updated label component.

The final visual pass moved the Oil anchor to the opposite side of its actual target band and separated the layer anchors from the Costly bed label. The final production build passed in 11.51 seconds; the refreshed anchored-label screenshot was inspected again.

## Midland-only workbench, localized oil and dynamic costly beds — December 8, 2026

This revision supersedes the scenario switcher, old surface extents, whole-area oil band and 54-candidate search described above.

- Restored desktop left-side Plan/Geology tabs with the map on the right; responsive mobile stacks them. Removed legacy scenarios and the scenario selector from the web entry point. Legacy APIs and backend regression fixtures remain intact.
- Reset world regenerates 7–10 irregular, rotated costly beds, changing their centers, dimensions and contours. Reset also changes terrain/oil and clears plans; Center rig is a separate action. Rendering and cost classification share the actual body shapes. Overlapping beds apply the override rate once.
- Oil occupies two irregular footprints in the thin dipping landing window, with oil-free seeds still supported. The world now spans 11,000 × 18,000 ft, with full-surface rig placement. Eleven distinct formation colors are shared between meshes and the sidebar key. Labels stay attached to their actual world positions.
- Two-patch searches evaluate 300 early-build/hold/build candidates. Default output has 93 feasible candidates and three distinct winners: shortest crosses about 1,460 ft of costly beds; lowest cost crosses none and has cost index about 9,277 versus 12,935 for shortest. Lateral scope differs and is displayed. Oil contact includes footprint boundaries; laterals stop at the first exit. This remains a sampled family search and midpoint material approximation.
- Browser configuration now runs the four current Midland workflows. The twelve legacy-view tests are retained as historical specs but are not run against the removed UI. Coverage includes left/right layout, no scenario switcher, real cost/exposure tradeoffs, labels moving with orbit, reset shape/position changes, localized and absent oil, all eleven color keys, full-surface picking, survey stations, stale requests, service recovery and mobile overflow.
- Production build passed in 22.39 seconds; upstream Zod annotation and bundle-size warnings remain. Desktop screenshots `midland-workbench.png` and `midland-local-oil.png` capture the updated layout and actual geometry; `midland-workbench-mobile.png` captures the mobile layout. No physical-device or engineering validation is claimed.

Backend final run: **43 tests passed in 91.45 seconds**, with the existing Starlette/AnyIO deprecation warning. The full-surface test now checks actual landing/toe membership in localized patches rather than assuming all northern rigs must head south. The browser rerun passed layout/tradeoffs, full-surface/survey/stale requests, and service/mobile workflows; the reset test exposed a test synchronization race (checking label count before the React Three Fiber scene committed). Its assertion now waits for rendered labels, and the targeted rerun result is recorded below. The live LAN entry point and proxied health endpoint were checked at `the configured LAN origin`.

Targeted reset/shape/oil browser rerun: **passed in 19.5 seconds** after waiting for scene labels. All four current browser workflows have now passed against the final app. Desktop and mobile captures were visually inspected. `git diff --check` passed.

## Lowest-cost ordering and feature occlusion follow-up

Lowest cost remains the initial objective/selected winner and is now first in the objective menu; the comparison rows are ordered by actual computed cost. Shortest remains an accurately labeled alternative.

Oil no longer has a higher draw priority than costly beds. Features share a dedicated subsurface depth prepass after the terrain/layers, then shade only their nearest surfaces with depth testing. This retains the underground cutaway while resolving feature intersections per pixel. Clearing the shared depth buffer explicitly restores its write mask, which translucent formation rendering leaves disabled. Route overlays remain visible.

Added a browser regression that renders intersecting boxes through the live feature materials and depth passes, then reads actual pixels from +X, −X, +Z and −Z cameras. It expects oil in front from two sides and the bed in front from the opposite sides. The route workflow also checks the lowest-cost default and first comparison row.

Validation: production build passed in 9.45 seconds (existing bundle/Zod warnings). The four-view pixel-depth regression passed in 4.2 seconds. The layout/tradeoff/lowest-cost-order workflow passed on its final rerun in 36.9 seconds; an earlier attempt overlapped source hot reloads and timed out waiting for the planning response. The final screenshot was reviewed after the depth-mask correction. Backend code was unchanged, so backend tests were not repeated. `git diff --check` passed.

## Complete UI cleanup and shared 3D depth — December 8, 2026

This supersedes the feature depth-prepass workaround and earlier opaque/alpha-hash layer experiments. Every map mesh now uses normal shared depth testing. There are no feature draw-order overrides, depth-buffer clears or always-on-top paths. Ground and feature bodies are opaque; formation layers use antialiased multisample alpha-to-coverage at 22% opacity (42% when highlighted), with normal depth writes. This produces smooth see-through layers without noisy hash stippling or object-sorted alpha-blending color flips. The final desktop and ridges screenshots were visually inspected after replacing hash transparency.

- Removed the header, easting/northing inputs, Show oil target, Surface view, source/disclaimer panel and simulation-related copy from the web interface. The placement instructions now precede Move rig. Map view starts collapsed. Full-surface click placement and lowest-cost default remain.
- Generator seed distribution is 40% empty, 55% one patch and 5% two patches. The browser automatically advances past empty seeds without displaying an empty world or requiring user resets. Default seed 0 has one patch; seed 42 has two. API tests retain empty-world behavior.
- Flat relief stays under 4 m, rolling relief is 150–300 m, and ridged relief exceeds 600 m. Bounds include these actual elevations; rendering, placement and API elevation agree. The starting pad remains graded.
- One-patch planning searches 150 candidates; the default returns two distinct alternatives, with lowest cost and maximum contact sharing a route. No duplicate winner is fabricated.
- Backend: **44 tests passed in 78.38 seconds**, including oil-frequency and terrain-relief checks, with the existing upstream deprecation warning. Production build passed in **11.84 seconds**, with the existing bundle/Zod warnings.
- Browser UI/reset/empty-seed-skip/mobile and full-surface-picking workflows passed on the final smooth-transparency app. The pixel-depth test checks opposite-side feature intersections, opaque-ground occlusion regardless of submission order, and a translucent foreground layer preserving both foreground and background colors. Its final targeted result follows below. An earlier assertion expected unmapped pure blue (255) instead of the renderer's tone-mapped blue (228); it now checks blue-only occlusion independently of tone-map intensity.
- Captures: `midland-clean-workbench.png`, `midland-ridges.png`, `midland-clean-mobile.png`. No physical-device or engineering validation is claimed.

Final targeted pixel regression: **passed in 7.0 seconds**. It verifies that red layer color and blue background are both present through translucency, with identical sampled color from opposite views and after reversing submission order. Both opaque-surface occlusion checks and all four feature-view checks pass. All three current browser workflows have passed on the final implementation. `git diff --check` passed.

## Two cost/contact objectives

Midland now ranks exactly two objectives. **Lowest cost** minimizes whole-well cost divided by actual lateral oil-contact footage, so the cost-focused comparison includes both expense and contact; the UI explains this explicitly. **Maximum contact** maximizes actual lateral contact without a cost term (stable route ID breaks contact ties). Shortest path is removed from Midland ranking and controls. Legacy scenario ranking remains unchanged.

The comparison always has two objective rows for a feasible plan, with separate labels, total estimated cost (CU), and CU per contact foot. Shared winners retain identical real geometry/estimates in both rows and an explicit shared-route note; no alternative is fabricated to force different results. Geometry is rendered once per unique route. Schema validation accepts the two Midland winner keys while retaining legacy three-objective validation.

Tests include a cheap low-contact route, a cost-efficient route, a high-cost maximum-contact route, cost-independent maximum-contact selection, shared winners, and actual costly-bed effects on the same trajectory. Browser assertions verify exactly two comparison rows/options, both cost columns populated, and no Shortest path. The row-count selector was narrowed to the comparison table after its first version also counted the survey table. Final results follow.

Validation: **45 backend tests passed in 67.99 seconds**; the targeted comparison/UI browser workflow passed in **21.6 seconds**; production build passed in **22.53 seconds**. Existing upstream deprecation, Zod annotation and bundle-size warnings remain. `git diff --check` passed. Rendering was unchanged in this follow-up; prior depth/transparency tests remain the applicable visual regression record.

## Rig placement camera and coincident objective routes

Move rig no longer activates the surface camera preset; toggling placement and clicking a new rig position preserve the current camera. Shared objective winners now render the same real geometry with an orange base stroke and green dashed center stroke. A compact legend identifies both objectives and explains a shared path. Separate winners still render separate real routes. No geometry is offset or duplicated into a fabricated alternative, and depth testing remains enabled.

The browser workflow checks the two shared-route stroke colors. The placement regression orbits the map first, compares camera position/orientation/zoom before and after Move rig and placement, and verifies the resulting planning request uses the clicked ground position. Production build passed in 15.11 seconds; existing bundle/Zod warnings remain.

## Distinct alternatives clarification

The user clarified that two actual paths are required, not two colored strokes on a shared winner. The planner now retains the true maximum-contact candidate and selects the lowest cost-per-contact candidate among meaningfully distinct paths: landing or endpoint positions must differ horizontally by at least 100 m. If the maximum-contact candidate itself has a better cost/contact ratio, the UI explicitly calls the second route **Cost-efficient alternative**. It does not claim that a deliberately distinct candidate is the global cost winner. If the search contains no distinct feasible path, the shared-path fallback remains honest instead of fabricating geometry.

Removed automatic surface-camera switching from Move rig and disabled orbit damping so a placement toggle cannot retain residual camera drift. The camera regression compares the actual position/orientation/zoom after a manual orbit, on entering placement and after clicking the ground. Default-planning regressions require two distinct route IDs and two comparison rows. Ranking tests cover a common best route plus the distinct runner-up. Results follow.

Validation: **17 Midland backend tests passed in 41.39 seconds**, both targeted browser workflows passed in **43.1 seconds**, and production build passed in **21.92 seconds**. The screenshot was inspected and shows two different trajectories and two different computed cost/contact estimates. Camera invariance passed after orbiting, entering placement and placing the rig. Existing upstream warnings remain; `git diff --check` passed.

## Numerical engineering audit and detailed bottom review — December 8, 2026

Camera fitting is now guarded by scenario identity. This fixes a remaining reset mechanism: clearing a plan changes page height/scrollbars and canvas width, previously rerunning the camera-fit effect. The browser regression now generates results first, orbits, enters placement, then moves the rig and clears results; position, orientation and zoom remain unchanged.

Corrections and checks:

- Replaced `acos(dot)` dogleg calculation with stable `atan2(norm(cross), dot)`, preserving the minimum-curvature ratio factor and explicit 30 m ↔ 100 ft DLS conversion.
- Replaced whole-interval midpoint material assignment with adaptive chord splitting at detected changes to 1 mm MD resolution. Overlapping beds still override the host once. Out-of-column fallback uses the appropriate top/bottom layer.
- Removed blanket 2% lateral shortening, which reduced even a reachable 7,500-ft cap to 7,350 ft. Cap-limited laterals now reach 7,500 ft; boundary-limited laterals stop one foot before the first detected exit.
- Added sampled terrain-clearance validation to world bounds, landing/toe membership, DLS and minimum contact checks. The review distinguishes common-datum TVD, wellhead elevation, kickoff TVD and kickoff MD.
- Added per-route phase, material and interval cost/contact accounting. The returned review reconciles material lengths with MD, cost contributions with total cost, station reconstruction and half-spacing cost/contact convergence. Records use meters internally; displayed per-foot rates are converted by 0.3048, matching displayed footage.
- Added contact and cost/contact ranks, and an explicit economic-dominance finding. Two distinct routes remain available, but a dominated alternative is identified as a comparison option rather than an economic recommendation.
- The bottom review explains the bounded candidate family and each actual section, including heading/inclination, MD/TVD, DLS, material exposure, cost and lateral contact. Its interval ledger is paginated in groups of 50, with exact cumulative totals. Reasons describe the actual parameterized search; they do not claim local reactive steering.

References checked: [Roman Shor's directional survey chapter](https://romanshor.github.io/Introduction-to-Drilling-Engineering/main/chapters/chapter12_dd_calculations.html), [SLB directional drilling practices](https://www.slb.com/resource-library/oilfield-review/defining-series/defining-directional-drilling), and [EIA upstream costs](https://www.eia.gov/analysis/studies/drilling/pdf/upstream.pdf). The 2016 cost report supports categories of cost drivers, not current prices. The review explicitly identifies CU as uncalibrated weights, geometric contact as distinct from production, and DLS as insufficient by itself to establish field drillability. No field/operating data was supplied; no real-well accuracy claim is made.

Validation: **50 backend tests passed in 101.16 seconds**. New tests check a published 900-ft, 0°→45°, 135°-azimuth example; straight dogleg stability; a known two-material chord integral; full lateral cap and boundary setback; phase/interval/material reconciliation; survey reconstruction and half-step convergence. All three browser workflows passed in **49.3 seconds**, including the detailed review/ledger and results-clearing camera regression. Rendering depth regression remains passing. The first production build passed in **13.19 seconds**; final per-foot display-rate validation follows below. Existing upstream warnings remain.

Measured default-plan checks through the live API: alternative cost 10,617.520896 CU and maximum-contact cost 9,608.628265 CU. Halving survey spacing changes these by 0.000556571 and 0.000333786 CU respectively, with zero detected contact difference. Maximum position reconstruction error is 5.10e-13 m; material-cost reconciliation error is below 3.3e-10 CU. These are numerical consistency results for this fixture, not field uncertainty bounds. The cost alternative is economically dominated and the review says so.

Final per-foot rate display build passed in **17.40 seconds**; the detailed-review/browser workflow passed again in **34.8 seconds**. The refreshed desktop screenshot was inspected; review tables and interval ledger retain matching units. `git diff --check` passed. Regenerate an existing plan to retrieve its new numerical audit; prior in-memory results do not contain the new review payload.

## Rock-aware route comparison and oil-target-first contact objective

This supersedes the earlier fixed-heading-only and cost-per-contact objective descriptions.

- The cost objective now minimizes **total drilling cost**, subject to minimum oil contact, with greater contact breaking cost ties. Minimum-contact, half-length and full-contact scopes are evaluated explicitly. CU/contact ft remains a displayed comparison metric, not the cost objective.
- After direct approaches are evaluated, the planner examines up to eight cost-ranked approaches crossing costly beds. It finds the first crossed bed on the inclined section and generates left/right smooth azimuth excursions (30°/50°) over a window around that body. The hold length is solved to preserve forward departure, and kickoff shifts earlier to preserve landing depth. Minimum-curvature integration determines every station and DLS.
- A detour is admitted only if it reduces total cost and costly-bed exposure while preserving oil contact within 0.01 m. It must still pass DLS, world, ground and target checks. The direct candidate stays in the comparison. This is bounded, rock-aware preplanning rather than live reactive control or globally optimal routing.
- The comparison no longer treats a shorter version of the same approach as a distinct path: the landing or a sampled pre-landing position must differ horizontally by at least 100 m. If a distinct alternative is not the absolute cost winner, the review remains explicit about that constraint.
- Every oil body gets a reachable-contact comparison from candidates that can land in it. The maximum-contact route and primary target are selected by contact without a cost term; overlapping connected oil footprints count contact once. The new table shows feasible routes, maximum reachable footage and the chosen target.
- The bottom review removes the old sentence denying rock-specific steering. It shows the chosen bed, bend direction/amplitude, added MD, before/after bed footage, equal-scope direct/detour costs and savings. It distinguishes scope-limited stopping from an oil-boundary exit. Azimuth changes are included in phase reviews.
- Half-step numerical checks now interpolate the midpoint tangent on the unit sphere, preserving valid minimum-curvature refinement when azimuth changes or wraps through north.

A default comparison before applying the pre-landing distinctness filter evaluated 280 candidates (153 feasible), rejecting 16 detours as more expensive. The accepted bed-1 detour adds 7.85 ft, reduces costly-bed exposure from about 361 ft to zero, and saves 1,371.97 CU at the same 1,000-ft contact scope. These are computed comparisons, not hardcoded route metrics.

Validation: **22 Midland tests passed in 197.93 seconds**, **29 legacy/API tests passed in 27.46 seconds**, and the targeted detour/target-comparison tests passed (**2 tests in 0.88 seconds**, one already included in the Midland run; 52 distinct backend tests covered). The rock-specific test checks preserved endpoint/contact, added MD, reduced cost and exposure, real azimuth changes and DLS; changing the material rate to cheap reverses the economic advantage. The target test verifies maximum contact ignores cost across two oil objects. **All three browser workflows passed in about 1.2 minutes**, including the new oil-body and detour explanation sections, camera preservation and shared-depth rendering. Final production build passed in **12.11 seconds**; existing upstream warnings remain. `git diff --check` passed.

### Rig imprint removal

- Removed the fixed ground-color rectangle and origin-centered terrain flattening. Natural relief now continues through the original rig location on all three terrain shapes.
- The default wellhead elevation now matches the interpolated surface. The rig platform remains attached to the movable rig.
- Added a regression checking natural relief around the former pad and correct default wellhead elevation. Kept the circular-build analytic fixture explicitly at its flat reference datum.
- Validation: all 53 backend tests passed; production build passed; all three browser cases passed (movement case rerun after increasing its route-generation wait from 15 to 30 seconds under concurrent test load). Camera preservation, surface picking, reset, route comparison, and transparent depth rendering passed.

### Live path generation

- Midland generation now streams real feasible candidate geometry and checked/feasible counts over NDJSON. Current winners use the same ranking and distinct-approach rules as the completed comparison.
- Candidate paths draw progressively in green/orange while planning continues. Preview samples are capped at about 240 points per path; completed geometry and numerical calculations retain their original resolution. No artificial planning delay is added.
- Rig movement/reset aborts the request, clears preview geometry, and cancels backend work at the next planning checkpoint. Ordinary JSON API clients retain the existing response.
- Validation: production build passed; streamed result/schema, invalid rig, and disconnect cancellation tests passed; existing JSON Midland API test passed. Browser checks passed for live geometry before completion, final comparison/reset, rig dragging with preserved camera, and depth/transparency. Reset during active preview also cleared it in a manual browser check.

### Combined controls and complete live candidate previews

- Removed the objective selector and Plan/Geology tabs. Planning and terrain controls share a scrollable sidebar with the same height as the map; the two final route comparisons remain.
- The stream batches every candidate that yields geometry, including candidates later rejected by cost/contact/constraints. Geometrically impossible attempts still contribute to counts but have no path to draw. Candidate IDs are delivered exactly once, with no throttle-based dropping.
- Tested paths share one faint line-segment geometry. GPU draw ranges animate existing buffers; winner paths keep their reveal progress when winners change instead of restarting from the rig. Preview rankings cache the exact three stations used by the distinct-approach rule, and a regression verifies streamed winners equal final winners.
- Validation: production build; three streaming tests plus the existing JSON API test; browser sidebar height/no tabs/no objective, complete streamed candidate coverage, fully revealed winner paths, reset, camera-preserving rig drag, and depth/transparency checks passed. The drag check was rerun with the same 45-second planning allowance as the main workflow after its earlier 30-second wait expired during active candidate evaluation. Manual software-WebGL preview inspection reported no JavaScript errors and confirmed candidates continued accumulating and Reset cleared the preview.

## UPDATE2: autonomous planning and full-lateral comparison

The current Midland engine supersedes the historical two-route/minimum-contact and scripted-detour behavior recorded above. It separates heading-state A*, material/prohibited-region queries, corridor smoothing with tangent circular arcs, continuous-trajectory validation, whole-well costing and objective selection. Conventional profiles remain available as baselines. The old planner is retained only for historical regression fixtures.

The optimizer compares Simple path, Lowest-cost full lateral and Maximum contact, using actual oil intersections and a configurable near-maximum contact floor. It permits shared winners. No current objective deliberately stops at 1,000 ft or half a lateral. Separate steering/material costs, stop reasons, Pareto points, reference failures, trajectory rejection reasons and computation limits are exposed. Live and final artifact metadata use the same source, including expanded corridor widths.

New tests exercise analytic straight/circular geometry, DLS limits, a genuinely discovered cheaper 3D bypass, prohibited boxes, corridor expansion, full-lateral termination, overlapping oil contact, near-maximum-contact selection, shared winners, absent baselines, actual autonomous results, cost accounting, KOP geometry and final half-step checks. Stream tests cover complete artifact delivery, matching final winners/metadata and disconnect cancellation. Browser workflows cover the three alternatives, independent visibility, reference/corridor overlays, detailed reviews, controls reaching the API, camera-preserving rig drag and normal depth rendering.

This remains a bounded discrete search with sampled landing/control proposals and finite-resolution validation. There is no global-optimality proof. Candidate runtime is elapsed discovery time; total runtime also includes final review. Geological difficulty and steering weights are uncalibrated CU, not field cost forecasts.

Final UI verification: production TypeScript/Vite build passed (15.72 s; existing large-chunk warning). All four current Chromium browser workflows passed (2.6 min), including live three-route comparison, independent visibility, drag/camera preservation, depth/transparency and traditional settings/full capped laterals. A separate rendered-workbench inspection found no JavaScript errors. Vite accepted the `the configured development hostname` Host header with HTTP 200 on port 5173. `git diff --check` passed.

Final backend verification: **63 tests passed in 252.76 seconds**, with one upstream Starlette/AnyIO deprecation warning. This clean run includes current optimization/streaming tests and retained legacy/geology/API regressions. The initial invocation from the repository root failed import collection; rerunning from `backend` as documented completed successfully. The test process survived the tooling restart and its complete result was collected afterward.


### Traditional-mode candidate coverage correction

Reproduced the default 40-evaluation result selecting `traditional-1` for all three objectives. Nested-loop truncation omitted landing-depth alternatives, and fixed hold angles missed reachable footprint entries. Traditional profiles now also solve hold inclination from actual oil-footprint landing samples; a deterministic farthest-point ordering distributes evaluations across the conventional parameter space. This allocation distance does not affect cost/contact ranking. Simple selection now uses integrated squared curvature after reversals and cumulative turn, ahead of its contact tie-break, so gentler conventional steering is preferred when total turn is equivalent. Cost and maximum contact retain their original objective rules and may share a winner.

Verification: all 11 optimization/streaming tests passed in 27.23 seconds, including a new default traditional-mode regression requiring diverse landings and a gentler Simple path distinct from the contact winner. The traditional-controls/full-lateral browser workflow passed (17.1 seconds overall). Existing shared-winner and contact-threshold tests still pass. `git diff --check` passed.

### Wider search budgets

Defaults increased from 40 to 240 continuous trajectory evaluations, 6,000 to 12,000 A* states per reference, and 45 to 120 seconds of search. UI/API upper limits are now 2,000 evaluations, 120,000 states and 600 seconds. Autonomous mode allocates up to 60 evaluations to conventional baselines and schedules four landing goals before their second route variants; reuse costs remain isolated per goal. Final cost/contact ranking is unchanged. Budgets remain upper bounds, with time/feasibility determining actual completed work.

Validation: 12 optimization/streaming tests passed (25.37 seconds), including default-budget and broad reference-scheduling regressions. Production build passed (16.86 seconds; existing chunk warning). The browser confirmed all three new defaults and passed the traditional-settings/full-lateral workflow. Existing fixture tests explicitly retain their smaller budgets to test those cases reproducibly.

A full default traditional run completed all **240 evaluations**, with **143 feasible** profiles and 97 rejected conventional landings, in **25.87 seconds**. Its Simple winner differed from the shared cost/contact winner. The returned response passed schema validation.

The full default autonomous run completed **240 evaluations**, **13 reference searches** (10 successful), **180 smoothing attempts**, and **111,618 expanded A* states** in **112.29 seconds**, finding 106 feasible trajectories. It reached the evaluation budget and selected three distinct objective winners on this fixture. Schema and increased-coverage assertions passed; distinct winners are observed results, not enforced selection constraints.

## Direct full-3D drilling search

The active autonomous planner now uses `optimization/hybrid.py` and `motion.py`, superseding the grid-reference/fillet stage described above. Continuous 3D position and drill tangent are carried through exact straight/circular motion primitives. Eight bend planes, two curvature magnitudes and a goal-directed control allow combined inclination/azimuth changes. The previous bend normal participates in state aggregation because reversal penalties depend on it. Geometry is never snapped to the bookkeeping cells. All curvature limits apply before a motion is expanded.

A shared tree serves multiple weighted goal queues, with full-pose spatial biarc terminal expansions. It can also accept an unplanned landing pose discovered inside the oil with a valid inclination. Expensive material is traversable at its actual rate; prohibited boxes are hard exclusions with an arc-to-chord clearance envelope. Complete paths are sampled at at most 3.048 m for independent survey, geology, cost/contact and half-step checks. Final full-well ranking retains the same three objectives, contact floor and shared-winner rules. There is no arbitrary cap on the number of curve sections.

The UI displays 3D state expansions, generated motions, terminal connections, entry guides, additional landings, completed-path failures and motion/connection failures separately. Live search branches show actual curved drilling motions. Former corridor controls are no longer exposed; their API fields remain compatible but are unused. The 12,000-state default now bounds the single shared search, rather than each separate old grid search.

New regression cases cover exact 3D arc displacement and DLS, nonplanar tangent-matching terminal arcs, infeasible tight turns, a cheaper route around costly rock, a prohibited slab that requires leaving the direct plane, thin exclusions, no-path handling and entry-pose diversity. The current-planner regression patches the old grid search and fillet constructor to raise if called, verifying that the autonomous result is generated directly by motion search.

Limits: weighted guidance, label aggregation, finite controls/entry guides and finite geological sampling prevent a global-optimality claim. Cost quadrature during expansion is coarser than final independent validation. This is curvature-constrained geometric planning, not a calibrated model of tool mechanics, torque/drag or hydraulic feasibility.

Final verification: **28 planner, motion, streaming and HTTP API tests passed in 210.15 seconds**, including the ordinary Midland JSON endpoint and budget-reason/count reconciliation. One upstream Starlette/AnyIO deprecation warning remains. Production TypeScript/Vite build passed (13.15 seconds; existing bundle-size warning). All **four browser workflows passed**: the comparison/live-branch test was rerun successfully in 2.8 minutes after replacing its obsolete `heading-state A*` text assertion; the rig/camera, depth/transparency and traditional-controls cases passed in the preceding run. The completed default workbench screenshot was visually inspected. An auxiliary screenshot attempt during concurrent software-WebGL runs timed out; the automated workbench capture completed successfully afterward.

The inspected default browser run expanded **11,048 continuous-pose states**, considered **198,846 drilling motions** and **11,073 terminal connections**, and found **two additional landings** beyond its 24 entry guides. It evaluated 91 completed profiles (55 feasible) before the time budget. These observed counts depend on runtime/load; they are not fixed demonstrations. The displayed selected autonomous route's half-step total-cost difference was approximately 0.00056 CU, with survey reconstruction error approximately 1.45e-12 m. `git diff --check` passed.

## Names, contact accounting and angular oil outlines

Renamed the current alternatives to **Conventional baseline**, **Minimum cost (near-max contact)** and **Maximum reservoir contact**. Corrected the previous legend/rendering color mismatch: baseline blue, minimum cost green, maximum reservoir contact orange; the live legend includes all three. API objective keys remain compatible.

The comparison now separates total wellbore reservoir contact, productive lateral contact and approach/landing contact. Detailed reviews show the additive breakdown and label per-section contact accurately. Selection and the near-maximum threshold still use total wellbore contact; this is stated explicitly rather than silently changing objectives.

New oil patches use an irregular 32-edge polygon with lobes and angular notches. The renderer and backend share the same vertex-radius formula; backend membership uses the exact ray/edge intersection, so the visible outline is also the contact boundary. Existing smooth shapes without outline metadata remain supported. Boundary regressions verify edge interiors, rotated/scaled world coordinates, inside/outside classification, angular wrap and seeded replay.

Verification: **15 geometry, optimization and streaming tests passed in 93.80 seconds**. The original conventional-ranking regression retains its original smooth footprint, since a changed reservoir can legitimately change its winners. **Two browser workflows passed in 28.7 seconds**, checking names, legend colors, separate contact columns, frontend polygon edges, capped laterals and depth/transparency. Production build passed (10.10 seconds; existing bundle warning). A fresh workbench screenshot was visually inspected and reported no JavaScript errors. `git diff --check` passed.


## Symmetric near/far entry search

Replaced the one-sided heading list with symmetric axes around both the reservoir orientation and the rig bearing. `optimization/entries.py` traces each contiguous crossing from an interior anchor to both boundaries and generates inward-facing entry poses for both ends, including paired inclination offsets. The old coarse pose deduplication no longer drops a crossing's opposite end.

Goal selection reserves the closest crossing, a greatest-contact crossing and an economical crossing meeting the estimated contact floor before filling the remaining budget with diverse pairs. Both feasible ends are retained and the nearer is attempted first. Priority estimates include a curvature-limited full-pose connection, material/steering costs and the full lateral. An infeasible direct connection does not discard the target; the motion search can still discover another approach. Final objective ranking has no distance preference and remains based on validated full-well cost/contact.

New regressions verify symmetric/reversed headings, paired entry orientations and contact, preservation of nearby and economical entries through the diversity filter, rig-relative axes, and complete-well minimum-cost winners on the nearer side for mirrored rig positions in uniform geology. The mirrored result costs agree within 1%.

Verification: **18 entry-pair, optimization, streaming and goal-diversity tests passed in 126.09 seconds**, including mirrored complete-well selections. The live three-alternative browser workflow passed in **2.6 minutes**, covering streamed paths, objective/contact consistency, visibility, route reviews and reset. `git diff --check` passed. Frontend code and objective ranking were unchanged by this correction.
