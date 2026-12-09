# Well Planner

Browser-based 3D trajectory planning against generated rock formations, with an inspectable numerical calculation record. This implementation started from [DESIGN.md](DESIGN.md); subsequent user instructions superseded its fixed-box geology, restricted pad, and branded interface.

**Synthetic geology and difficulty rates. Not suitable for planning or operating real wells.** CU denotes synthetic cost units; reservoir contact is a geometric measure, not predicted production.

![Running application](docs/midland-clean-workbench.png)

## Run locally or on your LAN

Prerequisites: Python 3.11+ and Node 20.19+ with npm. Verified on Python 3.13.5 and Node 20.19.2. No database, API keys, runtime LLM, or external font service.

From the repository root:

```bash
python3 -m venv backend/.venv
backend/.venv/bin/python -m pip install -r backend/requirements.txt
backend/.venv/bin/python -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000
```

In another terminal:

```bash
cd frontend
npm ci
npm run dev
```

Open **http://localhost:5173**. Vite binds to **0.0.0.0**; other devices on the same network can use **http://YOUR_LAN_IP:5173**. API requests and documentation use that same origin and are proxied to the localhost backend. No CORS configuration or public backend port is necessary.

To use a different backend port, set `DRILLPATH_API_URL` in an ignored
`frontend/.env.local` and run Uvicorn on that port. For a custom development
hostname, set `DRILLPATH_ALLOWED_HOSTS` to a comma-separated list of hostnames.
See `frontend/.env.example`. Keep deployment addresses and machine-specific
settings in local environment files.

## Midland Basin update

Midland is the only browser scenario, at `/`. Plan and Geology share one scrollable left sidebar matching the map height, without tabs or an objective selector. Mobile stacks controls above the map. Dragging the rig preserves the camera and cancels stale planning work. Legacy scenario APIs and regression fixtures remain available.

The comparison now implements [UPDATE2.md](UPDATE2.md), with three independently visible alternatives:

- **Conventional baseline:** a feasible conventional vertical/build/hold/build/lateral baseline, ranked for minimal steering complexity. Unavailable baselines are reported explicitly.
- **Minimum cost (near-max contact):** the lowest total whole-well cost among validated candidates achieving at least 95% of the greatest discovered contact. The percentage is configurable through 100%.
- **Maximum reservoir contact:** the greatest actual whole-well reservoir contact; lower total cost breaks contact ties within the configured tolerance (default 0.1 m). A route may legitimately win multiple objectives.

The route palette is blue for Conventional baseline, green for Minimum cost (near-max contact), and orange for Maximum reservoir contact. The comparison separates total wellbore reservoir contact, productive lateral contact, and approach/landing contact. Selection continues to use total wellbore contact; productive lateral contact is not silently substituted as the objective.

All laterals continue to a reservoir footprint/window exit, prohibited region, physical boundary, or configured length cap. The old 1,000-ft minimum-contact and half-length truncations and forced-distinctness rule are removed from the current planner. Lateral productivity and whole-well contact are reported separately; overlapping oil volumes count once.

Oil patches now use irregular 32-edge outlines with lobes and angular notches. The renderer and backend use the same polygon, including exact radial intersections with its straight edges; this is a shape refinement, not a claim of calibrated reservoir geology.

- **Reset world** regenerates 7–10 irregular costly beds and the terrain. Seeded worlds contain zero/one/two oil patches with frequencies 40%/55%/5%. The browser skips empty worlds automatically, including when an empty seed is loaded. The default seed has one patch; seed 42 has two. The generator still represents empty worlds through the API.
- Drag the rig directly on the terrain across E −4,500 to 6,500 ft and N −2,000 to 16,000 ft. A grab cursor marks the draggable rig; terrain elevation follows automatically, and orbiting pauses until release. The Move rig button and placement instructions are removed. **Center rig** recenters it. **Map view** starts collapsed.
- Terrain options now differ visibly: nearly flat relief is under 4 m, rolling relief is roughly 150–300 m, and ridged relief exceeds 600 m. The actual terrain mesh, API elevations and picking use those heights without vertical exaggeration. Terrain retains its natural relief at the initial rig location; the rig follows the surface elevation without baking a pad into the map.
- All eleven formation colors remain assigned to their geology. Layers use multisample alpha-to-coverage translucency with normal depth testing/writing, avoiding object-sorted alpha blending. Ground, rock bodies, oil and paths share normal depth; there are no forced feature draw orders or depth clears. Opaque ground occludes underground features, and the side cutaway reveals them through translucent layers. Short labels remain world anchored.
- The header, scenario switcher and simulation/provenance copy are removed from the web interface. Sources, assumptions and limitations remain documented in this repository.

### Direct 3D motion planning

**Traditional** mode evaluates conventional directional profiles, including hold inclinations solved from actual reservoir landing positions. Its evaluation order spreads the budget across headings, kickoff depths, landing depths and build rates. Simple selection ranks reversals, cumulative turn and integrated squared curvature before contact.

**Autonomous 3D** mode uses a shared, multi-goal **3D Hybrid A*** tree. Each search label holds continuous east/north/depth, a 3D unit drill tangent (inclination/azimuth), accumulated cost and the previous bend normal for reversal penalties. Successors are exact straight holds or circular arcs in arbitrary 3D planes. They can change inclination and azimuth together, and are not restricted to downward grid directions. The primitive set includes eight bend planes, two curvature magnitudes and a goal-directed bend. Every motion respects the maximum curvature before being admitted. There is no fixed number of turning sections.

The search is guided toward paired reservoir entry poses. Each horizontal crossing is traced to both ends, with headings sampled symmetrically around the reservoir axis and the rig-to-reservoir bearing. The target budget preserves a nearest crossing, a maximum-contact crossing and an economical near-maximum-contact crossing before adding diverse pairs. Near/far members stay together and are attempted nearer-first. Guide cost estimates include a curvature-feasible approach and the full lateral; only final independently evaluated full-well costs and contact choose winners. The search can also accept new landing poses encountered inside the oil with a valid lateral orientation. Feasible two-arc (biarc) terminal expansions match both the landing position and tangent exactly. Each connection is checked and costed like any other drilling motion. There is no polyline corner repair or post-search smoothing in the autonomous execution path. Expensive rock is a soft material cost; prohibited boxes are hard exclusions. Arc-length material quadrature and exact curvature/reversal penalties guide expansion. Independent final survey, terrain, geological and cost/contact checks still validate complete wells.

Search bookkeeping merges nearby position/orientation/bend-history labels; it never snaps the actual path geometry. Multiple weighted goal queues share one tree. This discretization, finite motion controls, sampled terminal poses and weighted guidance make it a bounded search without a global-optimality guarantee. The implementation is in `motion.py` and `hybrid.py`; the former grid/fillet algorithms remain only for historical tests.

Defaults remain 8°/100 ft maximum DLS, 95% contact eligibility, 7,500-ft maximum lateral, 240 completed trajectory evaluations, **12,000 expanded states across the shared search**, and 120 seconds of search. The maximum motion step defaults to 150 m and is further limited to a 30° turn per primitive. UI distances are feet. Controls allow up to 2,000 evaluations, 120,000 states and 600 seconds. Up to 60 evaluations supply conventional baselines; up to 24 diverse terminal guides share the autonomous tree. Search time excludes final selected-route review, which is included in total runtime. Former corridor settings remain API-compatible but are unused by direct motion search and removed from current controls.

Material cost reuses geological rate integration. Steering adds weighted cumulative curvature, integrated squared curvature and directional reversals, with default weights 25, 2,000 and 10 respectively. Material, steering and total CU are separate; CU is not a monetary estimate. Cost per contact foot is a secondary metric, never the optimization objective.

The comparison includes footage, actual contact, DLS, curvature, expensive-bed exposure, time to candidate discovery and exact lateral stop reason. A cost/contact Pareto plot includes all validated candidates. The bottom detailed review explains phases, material accounting, selection, survey calculations and half-step convergence, with a paginated interval ledger.

**Map view** starts closed. It provides independent visibility for the three alternatives, explored search branches, validated trajectories and rejected completed paths, alongside geology controls. NDJSON streams actual search artifacts and provisional winners; preview geometry is decimated for rendering, while numerical evaluation retains fine stations. Animation changes GPU draw ranges rather than rebuilding geometry every frame. Cancellation stops work at planner checkpoints. Ordinary JSON clients remain supported.

Minimum-curvature station spacing is at most 10 ft, with half-step checks on final routes. Material crossings detected by adaptive integration are refined to 1 mm along MD; lateral boundary stops are placed 1 mm inside the detected exit. Survey closure, material footage, cost and contact are reconciled. Finite sampling can miss very small tangent inclusions. This is a bounded search over continuous poses with discrete state aggregation and finite steering controls, not a proof of global optimality or an operational drilling model. Pressure, hydraulics, torque/drag, equipment feasibility and geological uncertainty are not modeled.

### Midland API and modules

Request `GET /api/v1/scenarios/midland?seed=42&shape=ridges`, then POST the returned `id` and `defaultRig` to `/api/v1/plans`. An optional `settings` object uses the names and bounds in the OpenAPI `OptimizationSettings` schema, for example:

```json
{
  "scenarioId": "USE_RETURNED_ID",
  "rig": {"east": 0, "north": 0, "depth": 0},
  "settings": {
    "method": "autonomous",
    "maxDlsDegPer100Ft": 8,
    "contactFraction": 0.95,
    "maxLateralM": 2286,
    "maxEvaluations": 240
  }
}
```

Replace the illustrative rig with the returned surface position. Send `Accept: application/x-ndjson` for streaming. The response contains selected routes and an `optimization` report with settings, motion/connection and completed-trajectory rejection reasons, search counts, Pareto points and drawable artifacts.

`backend/app/optimization/` separates `entries.py`, `hybrid.py`, `motion.py`, `geometry.py`, `field.py`, `trajectory.py`, `selection.py` and orchestration in `planner.py`. Existing Midland geology and survey functions remain in `midland.py`; `midland_review.py` supplies numerical reviews and `plan_stream.py` streams progress. The frontend uses `PlanningControls.tsx`, `OptimizationResults.tsx`, `BuildingPaths.tsx` and the existing Midland scene. Historical Midland regression fixtures explicitly call `legacy_plan_midland`; new optimization and streaming tests exercise the current planner. See [verification notes](docs/verification.md).

## Legacy generated-demo behavior (no longer exposed in the web UI)

The following sections document the retained legacy implementation and API, rather than the current Midland workbench.

- No product masthead, title, or promotional copy in the application.
- Every page refresh requests fresh generated geology. **Randomize formation data** also regenerates it.
- The model contains undulating terrain, folded soft/medium-hard/hard host formations, four irregular very-hard-rock bodies, and an irregular reservoir.
- A rig can be placed anywhere within the full 2400 × 1600 m surface, by clicking the actual terrain mesh or entering coordinates. Its depth follows local elevation.
- **Generate trajectories** evaluates 192 heading-adaptive candidates from the current rig position. Unique winners for shortest, lowest cost, and maximum contact are displayed; a path can win multiple categories.
- Generate is above the objective controls; objectives are gray and disabled until planning succeeds. Toggles and selected table rows use the actual rendered route color.
- Selection and objective recommendation are independent. Costs, contact, and curvature come from generated geometry. Editing coordinates cancels pending requests, clears stale paths, and resets playback.
- Playback follows cumulative measured depth over 12 visual seconds. The selected route uses a single clean stroke, without an overlapping glow.
- **Heatmap** hides the rocks and shows red where a vertical descent to reservoir depth crosses a very-hard-rock body; clear columns are green. **Layer scan** is a separate depth-slice control spanning 0–2000 m, colored by the actual material rate. The two views are mutually exclusive.
- **Calculations & decisions** opens a pane for the selected route with Bézier control points, formulas, material cost arithmetic, every integration subsegment and curvature calculation, a search decision tree, every candidate's checks, and all feasible objective rankings.
- **Export plan** downloads the full plan and audit records at full precision as `well-plan.json`. Tables show rounded values and paginate detailed calculations.

![Difficulty heatmap](docs/heatmap.png)
![Calculation and ranking pane](docs/calculation-pane.png)

## Numerical model

All domain coordinates are meters: east, north, positive-down depth relative to a common reference plane. Terrain elevation can put surface depth above or below zero. Rendering uses `(east, -depth, north)` uniformly.

The following procedural geology and candidate-search descriptions cover the retained legacy generated-demo engine. The current Midland optimizer is described above.

### Procedural geology

`terrain.py` generates a versioned model from a 31-bit seed. Four shared 41 × 29 horizon grids define the surface, soft/medium boundary, medium/hard boundary, and basement. Independent boundary fields use different orientations, wavelengths, phases and amplitudes; minimum separation preserves nonintersecting layers with varying thickness. Each layer is a closed indexed mesh with complete upper/lower surfaces and all four walls, following those independent horizons. All faces carry its own camera-independent rock color and pattern. The ground cover uses grass, dirt and sand colors selected from slope and a seeded moisture field; these are visual surface-cover categories, not additional cost-model materials. A Cutaway toggle removes the front half and constructs a closed exposed section; normal view shows complete solid volumes. Renderer and planner use the same grid triangle split and interpolation.

Very-hard bodies and the reservoir are radially perturbed ellipsoids. For normalized direction u:

```text
r(u) = 1 + amplitude × sin(3u.x + phase)
                     × cos(4u.y − phase)
                     × sin(3u.z + 0.5)
```

The planner uses this implicit membership function, and the renderer tessellates the same radial function. The display mesh approximates the analytic body boundary. Geological material comes from the local horizon depths, with very hard bodies overriding the host rate. Reservoir membership is tracked independently of material.

Layer scan classifies 40 m slice cells at their centers using these same fields and rates. The obstruction heatmap samples vertical columns in 10 m increments, through very-hard bodies to reservoir depth; it is a vertical obstruction projection, not a route-specific collision check. This is a material-difficulty map, not total well cost, predicted drilling time, or a hazard probability map. The rectangular lateral boundary is the survey extent; the layer boundaries themselves follow the generated folded surfaces.

### Candidate search

The procedural planner enumerates:

- kickoff offsets: 180 / 330 m below the local surface;
- heading rotations: 0 / −90 / +90 / 180° relative to the rig-to-reservoir bearing;
- landing offsets: −0.65 / −0.15 of the reservoir radius in that heading;
- perpendicular detours: −320 / 0 / +320 m;
- handle lengths: 350 / 550 m;
- endpoint offsets: 0.35 / 0.75 of the reservoir radius.

That is 192 candidates. Each has a vertical section, cubic Bézier build with a tangent-aligned sinusoidal detour, and a straight lateral. Endpoints differ within the reservoir. The method is a bounded family search, not a global optimizer.

Each candidate is checked for valid handle depth, world/terrain bounds, nondecreasing depth, reservoir endpoint, at least 50 m contact, and approximate maximum DLS ≤10°/30 m. Rejection stops at the first failed check, and subsequent checks are explicitly not run. The audit retains actual observations and thresholds.

For every dense chord, `n = ceil(length / 5)` equal subsegments are classified at their midpoints. Length, cost, and contact are summed. A separate 5 m arc-length resampling supplies stations and adjacent chord angles for DLS. Material integration, displayed station geometry, and curvature share one underlying dense curve.

Ranking uses objective and secondary metrics rounded to 1e-6, then stable candidate IDs:

- shortest: length, cost, ID;
- lowest cost: cost, length, ID;
- maximum contact: descending contact, cost, ID.

A generated seed is immutable and reproducible through its `terrain-v1-SEED` ID. Reloading generates a different seed; changing the objective on a plan does not regenerate it. No scenario database or mutable shared plan is used.

## Architecture

| Module | Responsibility |
| --- | --- |
| `backend/app/midland.py` | Midland seeded geology, minimum-curvature trajectories, localized oil and costly-bed evaluation |
| `frontend/src/Midland.tsx` / `MidlandGeology.tsx` / `MidlandLabels.tsx` | Current sidebar workbench, feature meshes and world-anchored labels |
| `backend/app/terrain.py` | Seed generation, horizon interpolation, body membership, material classification |
| `terrain_planner.py` | Heading-adaptive search, feasibility decisions, ranks |
| `geometry.py` | Bézier/polyline geometry, resampling, approximate curvature |
| `metrics.py` / `audit.py` | Numerical integration and complete per-operation audit records |
| `models.py` / `main.py` | Pydantic contracts, bounded input, FastAPI routes and error handling |
| `frontend/src/Geology.tsx` / `terrain.ts` | Natural formation meshes, exact shared grid interpolation, difficulty slices |
| `WorldScene.tsx` | Camera, surface picking, rig, routes, distance-based playback |
| `CalculationPane.tsx` | Calculations, decision tree, candidate traces, objective rankings |
| `App.tsx` / `api.ts` / `types.ts` | State, cancellation, response validation and comparison |

The original deterministic 108-candidate fixture remains in `data/default.json` and `planner.py` for regression tests against DESIGN.md. It is **not** the scene loaded by the application.

## API

| Method | Endpoint | Result |
| --- | --- | --- |
| GET | `/api/v1/health` | Process health |
| GET | `/api/v1/scenarios/midland?seed=42&shape=ridges` | Current Midland world with localized oil and irregular costly beds |
| GET | `/api/v1/scenarios/generated` | Fresh seeded terrain; Cache-Control: no-store |
| GET | `/api/v1/scenarios/generated?seed=42` | Explicit replay of a generated scenario |
| GET | `/api/v1/scenarios/default` | Original fixed regression fixture |
| POST | `/api/v1/plans` | Unique winners, stations, metrics, detailed calculations and search audit |
| GET | `/docs` | Interactive documentation |

For a generated scenario, POST its returned `id` and `defaultRig` (or a surface point computed from its horizon grid):

```json
{"scenarioId":"terrain-v1-SEED","rig":{"east":200,"north":800,"depth":"USE_RETURNED_SURFACE_DEPTH"}}
```

Invalid requests return 422, unknown scenario IDs 404, requests exceeding 4096 bytes 413. An infeasible valid search returns 200 with empty alternatives and rejection diagnostics. Unsupported or malformed service responses produce explicit UI errors. The frontend does not fall back to mock metrics.

## Tests and build

```bash
cd backend
.venv/bin/python -m pytest -q
```

```bash
cd frontend
npm run typecheck
npm run build
npx playwright install chromium
# With both servers running:
npm run test:e2e
```

Tests cover the original fixed fixture, generated seed replay and refresh, natural material boundaries, full-surface positions, trace accounting, reconstructed cost/contact/DLS, request validation, and browser interaction. The active browser tests cover the Midland workbench and per-pixel feature occlusion, using default/explicit seeds for repeatable checks and a fresh seed for reset. Legacy-view browser specs are retained but excluded because those views are no longer exposed.

See [verification notes](docs/verification.md) for actual executed results and remaining limits. Pure procedural planning observed approximately 2.6–3.6 seconds for five seed-42 rig positions during implementation; this is not a load or HTTP benchmark. Returning complete audit records increases response size.

## Limitations and provenance

This is a geometric educational prototype. No validated geological interpretation, tool feasibility, pressure, hydraulics, torque/drag, production simulation, clearance uncertainty, or operational control. The difficulty rates are synthetic. Finite geological/terrain sampling and body tessellation remain approximations. The active autonomous planner computes circular-arc curvature analytically; legacy geometry and heatmap methods retain their documented approximations.

The Midland app supports numeric planning, comparisons and survey tables without WebGL. The 3D scene requires WebGL; legacy playback/export are no longer exposed in the web UI. The terminal-browser instance used in development has WebGL disabled; the complete scene is tested separately in Chromium with software WebGL. Physical-device/browser coverage and production deployment are not claimed.

The Vite development server supports LAN demonstrations. A production deployment would need static hosting and a same-origin API reverse proxy. The production bundle includes Three.js and is substantial. No authentication, persistence, or cloud hosting is implemented.

Original domain references are in [DESIGN.md §20](DESIGN.md), including Halliburton COMPASS and SLB directional drilling terminology. Implementation references include [React Three Fiber](https://r3f.docs.pmnd.rs/getting-started/introduction), [Three.js](https://threejs.org/docs/) and [FastAPI](https://fastapi.tiangolo.com/). React 18 pairs with React Three Fiber 8. The lockfile is generated by npm.

Codex generated and revised this application, tests, and documentation from the supplied specification and user feedback, and executed the checks recorded here. No independent domain-engineering validation has occurred.


Algorithm background: [Hybrid-state A*](https://ai.stanford.edu/~ddolgov/papers/dolgov_gpp_stair08.pdf) motivates continuous poses with discrete search bookkeeping. [Biarc interpolation](https://www.ryanjuckett.com/biarc-interpolation/) describes matching endpoint tangents with circular arcs. This implementation uses its own 3D drilling controls and tests; it does not use a planar car model or claim those sources validate drilling feasibility.
