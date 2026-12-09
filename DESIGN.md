# DrillPath — 3D Well Planning & Trajectory Decision Support

**Version:** 1.0  
**Status:** Implementation specification (not an implemented application)  
**Audience:** Developer / AI coding agent / technical interview reviewer  
**Target:** A working browser-based proof of concept with a reproducible demonstration

> **Scope and disclaimer:** DrillPath models synthetic geology and evaluates simplified, geometric well trajectories. It is an educational decision-support prototype, not certified drilling engineering software, not a geological interpretation system, and not suitable for planning or operating real wells. Costs are synthetic cost units; reservoir contact is a geometric proxy, not a production or reserve forecast. Nothing in this design controls real equipment.

## 1. Executive summary

DrillPath is an interactive 3D application for comparing alternative directional well trajectories before drilling begins. A user places a drilling rig on a virtual ground surface, selects an underground oil-bearing rock region, and asks the system to generate candidate trajectories. The planner searches a family of curved well paths, rejects candidates that violate the demo's geometric constraints, calculates engineering-inspired metrics, and presents the alternatives side by side.

The central demonstration is that **the shortest route is not necessarily the least expensive or the most valuable route**. A direct path can cross a difficult formation, whereas a longer detour can avoid it. A different candidate can remain inside the reservoir for a longer distance at the expense of additional drilling.

The application should have four equally visible pillars:

| Pillar | Product capability |
|---|---|
| Well planning | Select a rig location, inspect geology, define a target region and constraints. |
| Trajectory design | Generate and evaluate curved three-dimensional paths with vertical, build and lateral sections. |
| Decision support | Compare alternatives, explain recommendations, and allow the user to choose. |
| Engineering tradeoff analysis | Quantify length, formation difficulty, synthetic cost, reservoir contact and curvature. |

The defining product experience is the 3D scene, not a dashboard full of charts. Every metric and recommendation must trace back to actual generated geometry. No AI/LLM is needed at runtime.

## 2. Industry context and project motivation

Halliburton's Landmark COMPASS software publicly describes directional path planning, survey management and anti-collision analysis. Its Digital Well Program describes integrated well planning, engineering and automation, including time and cost analysis. DrillPath is independently designed around a tiny subset of similar problem categories, not a reproduction of either commercial product.

The project also connects robotics to industrial engineering: a robot navigates from a start to a goal using a spatial model and constraints; a well planner searches possible underground trajectories given surface position, target, geology and trajectory constraints. The analogy is useful, but a drill does not move freely like a robot; wellbore curvature, pressure, tool limitations, and other engineering considerations require specialized models that this prototype deliberately omits.

### 2.1 User persona

A hypothetical junior well planner comparing preliminary trajectory concepts before a more complete engineering review.

### 2.2 User story

> As a well planner, I want to place a rig, visualize possible routes to an oil-bearing formation and understand the tradeoffs among them, so that I can select a promising concept for further engineering investigation.

### 2.3 Success criteria

- A new user can understand the demo in under two minutes.
- The user can move the rig and regenerate actual, different trajectories.
- The default scenario produces distinct shortest, lowest-cost and maximum-contact alternatives.
- Routes are generated and scored algorithmically, not merely decorative splines with fabricated numbers.
- The recommendation changes when the objective changes, and its explanation is numerical and transparent.
- Every invalid or infeasible input has a clear UI response.
- The repo includes reproducible startup instructions, tests, assumptions and limitations.

## 3. Scope and delivery priorities

### P0 — Must ship for the interview

1. Browser-based orbitable 3D underground cutaway scene.
2. Ground-plane rig placement by clicking, plus coordinate inputs for accessibility and exact positioning.
3. One reproducible synthetic geological scenario: three depth layers, a localized hard-rock volume, and a reservoir volume.
4. Automatic parametric candidate generation, validation and deterministic scoring.
5. Up to three distinct candidate routes, rendered in different colors, with route selection.
6. Comparison table, objective selector, recommended route and explanation.
7. Start/pause/reset playback of the selected planned trajectory (simple geometric progression; no actual drilling physics).
8. A small FastAPI service with a planning endpoint, input validation, OpenAPI documentation and deterministic planner tests.
9. README containing commands, architecture, sources and honest limitations.

### P1 — If P0 is complete

- Select or reposition reservoir region; alternate synthetic scenarios.
- Additional exclusion volumes or existing wells (explicit geometric clearance checks only).
- Depth slider, section view, downloadable JSON plan, editable material costs.
- Pareto-front view and weighted objective controls.
- Dockerfile or Docker Compose; CI test workflow; deployment instructions.

### Explicit non-goals

No authentication, accounts, database, WebSockets, real sensor telemetry, production simulation, physical drill steering, machine learning, real-world cost estimates, real geological files, full WITSML compliance, operational safety certification, or advanced reservoir engineering. Do not spend time adding infrastructure solely to list technologies. The core planning service is stateless; a database is unnecessary for this version.

## 4. Product workflow and UX

### 4.1 Main workflow

1. Load the built-in scenario and display the rig at its default position.
2. Show the user a world legend, reservoir volume and hard-rock volume.
3. Enter **Place rig** mode and click the permitted surface region; show exact east/north coordinates.
4. Confirm the placement and mark any existing result stale. Do not silently reuse previous paths.
5. Select an objective (Shortest, Lowest estimated cost, or Maximum reservoir contact).
6. Click **Generate trajectories**. The frontend submits the selected location and scenario to the planner.
7. Render candidate trajectories in the 3D scene and list their computed metrics.
8. Select an alternative to emphasize it and see material breakdown, curvature and tradeoff explanations.
9. Click **Play trajectory** to animate a bit marker along the selected path.
10. Change the objective to see a new recommendation without regenerating unchanged geometry. Move the rig and generate again to show actual planning behavior.

### 4.2 Desktop layout

```text
┌────────────────────────────────────────────────────────────────────────────┐
│ DRILLPATH     Well planning / Scenario 01     SYNTHETIC MODEL    Reset      │
├────────────────┬──────────────────────────────────────┬────────────────────┤
│ PLAN INPUTS    │  INTERACTIVE 3D SUBSURFACE VIEW       │  DECISION SUPPORT  │
│                │                                      │                    │
│ Place rig      │        Surface + rig                 │ Recommended route  │
│ East  200 m    │      ┌────────────────────┐          │ Lowest cost        │
│ North 800 m    │      │ layered geology   │          │ Explanation        │
│                │      │   ╲    hard rock   │          │                    │
│ Target region  │      │    ╰───╮           │          │ Route A  Length    │
│ Reservoir 01   │      │   ╲    ╰── oil ──  │          │ Route B  Cost      │
│                │      └────────────────────┘          │ Route C  Contact   │
│ Objective      │                                      │                    │
│ [Lowest cost]  │   Orbit / zoom / reset camera        │ Formation breakdown│
│ [Generate]     │   [Play] [Pause] [Reset]             │ Curvature estimate │
├────────────────┴──────────────────────────────────────┴────────────────────┤
│ COMPARISON TABLE: Length | Cost units | Hard rock | Reservoir contact | Bend│
└────────────────────────────────────────────────────────────────────────────┘
```

The desktop 3D canvas should occupy at least half of the usable width. On smaller displays, stack the planning controls, viewport, and comparison panel. Never make the canvas the sole way to operate the app.

### 4.3 Visual direction

- Professional engineering application: dark slate background, restrained typography, compact labels, legible measurements.
- Use a translucent cutaway block, wireframe edges and/or layer visibility toggles so routes are not obscured by solid geology.
- Use a visible ground grid and simple rig model (base, vertical derrick, drill start marker). Do not spend time on photorealistic assets.
- Layers: muted tan/gray; hard rock: orange-brown; reservoir: translucent teal. Show a legend explaining that the reservoir represents oil-bearing rock, not a liquid cavern.
- Routes: blue for shortest, orange for lowest cost, green for maximum contact. Also use text labels, identifiers, and differing line widths/opacity to avoid color-only distinctions.
- Recommended route is emphasized; selected route is separately indicated. Other routes remain visible at lower opacity.
- Camera orbit/pan/zoom and home view are always available. Only ground-plane picking is enabled in Place Rig mode; clicking to orbit must not move the rig.
- Show synthetic-model disclosure near the scene and cost/contact definitions near the metrics.

### 4.4 UI states

| State | Behavior |
|---|---|
| Initial | Default scene, rig, target; prompt to generate or auto-generate once. |
| Planning | Loading indicator, disable duplicate submission; allow orbiting. |
| Ready | Show alternatives, table, recommendation and playback controls. |
| Stale | Rig/scenario changed; old paths hidden or clearly labeled stale; playback disabled. |
| No feasible candidates | Explain that the sampled family produced none, not that no real well can be drilled. Offer reset or another start. |
| API error | Display actionable error and retry. Never substitute mock metrics silently. |
| Playing / paused | Show animated bit and progress; camera remains interactive. Stop playback on selection or input change. |
| WebGL unavailable | Explain the issue and keep numeric planning controls and results accessible. |

## 5. Domain model and coordinate conventions

All domain coordinates and calculations use meters. Let a point be `(east, north, depth)` where depth is positive downward, with surface depth zero. Convert only at the rendering boundary:

```text
threeJsPosition = (east, -depth, north)
```

Use one uniform render scale and one scene origin for all axes; never exaggerate depth without a conspicuous indication, and never measure using render-space positions. The planner is authoritative for all metrics.

### Key concepts

- **Measured depth (MD):** cumulative distance along the trajectory, starting at the rig. Final MD is the total path length.
- **True vertical depth (TVD):** depth below the common reference surface. At the endpoint in the default scenario, TVD is 1,425 m.
- **Kickoff point (KOP):** point where the initial vertical section starts curving.
- **Inclination:** angle between the local path tangent and vertically downward direction (0° vertical; 90° horizontal).
- **Azimuth:** heading clockwise from north, computed with `atan2(deltaEast, deltaNorth)`; undefined for a perfectly vertical segment.
- **Dogleg severity (DLS):** change in direction normalized by along-hole distance. This prototype uses an approximate polyline-based curvature measure in degrees per 30 m, not a certified directional survey calculation.
- **Reservoir contact:** length of generated path inside the modeled oil-bearing volume. Contact alone does not predict production, recovery, or well economics.

## 6. Synthetic geological world

The default world is deterministic, deliberately simple and designed to create visible tradeoffs. Do not imply these are Houston geology or actual field measurements.

### 6.1 Default scenario data

World bounding box: east `[0, 2400]`, north `[0, 1600]`, depth `[0, 2000]` meters. Rig placement is restricted to east `[100, 500]`, north `[400, 1200]`, depth `0` for the MVP. This keeps the rig west of the reservoir and simplifies the trajectory family. Show the permitted pad area visually; explain the restriction if clicked elsewhere.

Default rig: `(200, 800, 0)`.

| Base layer | Depth range (m) | Cost rate (synthetic CU/m) |
|---|---:|---:|
| Upper formation | 0–450 | 1.5 |
| Middle formation | 450–1050 | 2.0 |
| Lower formation | 1050–2000 | 2.5 |

Localized volumes:

| Volume | East range | North range | Depth range | Behavior |
|---|---:|---:|---:|---|
| Hard-rock lens | 650–1150 | 650–950 | 650–1150 | Override cost rate to 7 CU/m; traversable, not an obstacle. |
| Reservoir R1 | 1400–2200 | 500–1100 | 1350–1500 | Count contact length; base drilling rate remains unchanged. |

CU means **cost units**; no currency conversion or actual price estimate is implied. Layer boundaries use half-open intervals except the final world boundary; volume bounds are inclusive. This convention must be consistent across planner and renderer. If future exclusion volumes overlap materials, exclusion takes precedence for feasibility; hard rock overrides base material for cost, and reservoir membership is a separate attribute. Do not double-count material cost.

### 6.2 Why a localized hard-rock lens matters

If every rock layer spanned the entire world horizontally, all downward routes would have to cross every layer. A bounded hard-rock body makes lateral detours meaningful. The 3D view must make its finite east, north and depth extents apparent.

### 6.3 Scenario serialization

Keep one canonical `default.json` shared through the backend API, rather than duplicate numeric constants in frontend geometry and planner. Represent every volume as an axis-aligned bounding box. Avoid a dense voxel grid: this small analytic model is easier to test and explain.

```json
{
  "id": "synthetic-01",
  "units": "m",
  "bounds": {"east": [0, 2400], "north": [0, 1600], "depth": [0, 2000]},
  "rigPad": {"east": [100, 500], "north": [400, 1200]},
  "defaultRig": {"east": 200, "north": 800, "depth": 0},
  "layers": [
    {"id": "upper", "minDepth": 0, "maxDepth": 450, "costRate": 1.5},
    {"id": "middle", "minDepth": 450, "maxDepth": 1050, "costRate": 2.0},
    {"id": "lower", "minDepth": 1050, "maxDepth": 2000, "costRate": 2.5}
  ],
  "hardRock": {"east": [650, 1150], "north": [650, 950], "depth": [650, 1150], "costRate": 7},
  "reservoir": {"id": "R1", "east": [1400, 2200], "north": [500, 1100], "depth": [1350, 1500]},
  "planner": {"sampleStepM": 5, "demoMaxDlsDegPer30M": 10, "minContactM": 50}
}
```

## 7. Trajectory generation algorithm

### 7.1 Approach: bounded parametric search

Use deterministic enumeration of a family of smooth, directed trajectories, not hardcoded routes or A* on an unconstrained grid. A conventional shortest-path search could produce sharp corners or paths that cannot be followed by a drill; incorporating direction into a graph search is more complex than needed for this MVP. A parametric family gives control over entry angle, curve shape and horizontal landing.

This is a real search over candidate geometries, but only within the specified family. It is not a proof of global optimality. Do not label the algorithm A*, Dijkstra, AI optimization, or a production well planner.

### 7.2 Anatomy of a candidate

Each trajectory consists of:

1. A straight vertical section from rig `S` to kickoff point `P0`.
2. A cubic Bézier build section, with an optional smooth north/south detour.
3. A straight eastward lateral section ending inside the reservoir.

Different candidates can enter the reservoir at different positions and finish at different points inside the same target region. The objective is to reach and contact that region, not to reach an identical fixed point. The UI must say this explicitly when comparing lengths. All endpoints are in the eastern part of R1; optional future exact-point mode would need a different candidate family.

### 7.3 Candidate parameters

| Parameter | Values for default scenario |
|---|---|
| Kickoff depth `k` | 250, 400, 550 m |
| Landing east `L` | 1450, 1750, 2000 m |
| Lateral detour `b` | -450, 0, +450 m |
| Bézier handle length `h` | 300, 500 m |
| End east `E` | 2050, 2180 m |

The Cartesian product contains 108 tuples before filtering. Use a stable tuple ordering; assign a stable identifier derived from the tuple, not from its rank. The landing north coordinate is 800 m, landing depth 1425 m. For start `S=(sx,sy,0)`:

```text
P0 = (sx, sy, k)
P1 = (sx, sy, k+h)
P2 = (L-h, 800, 1425)
P3 = (L,   800, 1425)
F  = (E,   800, 1425)
```

Require `E>L`, `k+h<=1425`, and `L-h>=sx`. The cubic curve for `t∈[0,1]` is:

```text
B(t) = (1-t)^3 P0 + 3(1-t)^2 t P1 + 3(1-t)t^2 P2 + t^3 P3
C(t) = B(t) + (0, b*sin(pi*t)^2, 0)
```

The detour term is zero at both ends and has zero first derivative there. The curve starts vertically and ends heading east horizontally, tangent-aligned with the adjacent straight sections. The detour creates possible routes around the hard-rock lens without hardcoding which one wins. Curvature can still be excessive; validation is required.

### 7.4 Sampling and numerical evaluation

- Create dense curve points at `t=0,1/300,...,1` and append the straight-segment endpoints, removing duplicated junctions.
- For length/cost/contact integration, subdivide each straight chord into `ceil(chordLength/5)` equal subsegments (at least one). For each subsegment, classify its midpoint against the scenario volumes and accumulate its length and cost.
- For curvature and rendering/playback, resample the dense polyline at approximately 5 m cumulative arc-length intervals, retaining the exact first/last point. Carry the leftover spacing across segment boundaries. Ignore duplicate points.
- Evaluate metrics on the same underlying candidate geometry; do not use a visually smoothed rendering spline as a second source of truth. A rendered polyline/tube must stay close to the computed path, particularly near material boundaries.
- Midpoint classification is approximate at boundaries. The fixture and tests should permit small numerical differences. If exact length through boxes is desired later, implement segment/AABB clipping; do not claim exact geological intersections now.

### 7.5 Geometric feasibility filters

Reject candidates if any of the following apply:

- Non-finite coordinates, repeated/degenerate overall geometry, or parameters failing the inequalities above.
- Start does not equal the requested surface point; end is outside the target volume.
- Dense samples or resampled path leave the world bounds or go above the surface.
- Depth decreases beyond numerical tolerance; this family assumes vertical-to-horizontal trajectories without upward segments.
- Endpoint and path fail the minimum 50 m reservoir contact criterion.
- The estimated maximum dogleg severity exceeds the configured **synthetic demo limit** of 10 degrees per 30 m.

For successive points `a,b,c`, calculate:

```text
u = b-a; v = c-b
angle = degrees(acos(clamp(dot(u,v) / (norm(u)*norm(v)), -1, 1)))
dls = angle * 30 / ((norm(u)+norm(v))/2)
```

Skip only negligible zero-length segments; do not divide by zero. This is a simplified curvature proxy and the numeric threshold is deliberately chosen for the synthetic scenario. It is **not** an industry-approved or equipment-specific drilling limit. A candidate labeled "passes demo constraints" is not guaranteed drillable or safe. Real trajectory design requires specialized engineering models and validation, including pressure, casing, torque/drag, clearance uncertainty and tool capabilities.

If implementing P1 exclusion volumes, use segment/AABB intersection or conservative sampling with margins, reject intersecting candidates, and document limitations. Hard rock itself is NOT an exclusion volume.

### 7.6 Planner pseudocode

```python
def plan(scenario, rig):
    validate_rig_and_scenario(scenario, rig)
    feasible = []
    rejected = Counter()
    for params in stable_parameter_grid(scenario):
        if not parameter_constraints_ok(params, rig):
            rejected["parameter_constraints"] += 1
            continue
        dense_path = build_vertical_bezier_lateral(rig, params)
        if not geometric_bounds_ok(dense_path, scenario):
            rejected["bounds_or_depth"] += 1
            continue
        metrics = integrate_material_metrics(dense_path, scenario)
        points = resample_by_arc_length(dense_path, 5.0)
        metrics.max_dls = estimate_max_dls(points)
        if metrics.reservoir_contact < scenario.min_contact:
            rejected["insufficient_contact"] += 1
            continue
        if metrics.max_dls > scenario.demo_max_dls:
            rejected["demo_curvature"] += 1
            continue
        feasible.append(Candidate(params.id, params, points, metrics))
    return choose_alternatives(feasible), diagnostics(feasible, rejected)
```

No runtime randomness is required. Identical requests should return identical geometry, metrics and ordering. The use of pure functions allows testing independent of the web framework.

### 7.7 Complexity

Let `K` be the number of candidate tuples, `N` the maximum sampled subsegments/points per candidate, and `V` the number of geological volumes/layers inspected per sample. Naive material classification takes `O(K*N*V)` time; geometry generation/curvature takes `O(K*N)`; sorting candidates takes `O(K log K)` if used. Retaining all candidate points takes `O(K*N)` memory. For the small fixed scenario, this is manageable. To scale, retain only selected candidate points or use spatial indexing, vectorized computation, background jobs or a more appropriate optimizer. No such scalability claim is made for the prototype without benchmarks.

## 8. Engineering tradeoff analysis

### 8.1 Calculated metrics

For each sampled subsegment `i` with length `ds_i`, classify midpoint material `m_i`, hard-rock membership `H_i` and reservoir membership `R_i` independently.

```text
length_m           = sum(ds_i)
synthetic_cost_cu  = sum(ds_i * rate(m_i))
hard_rock_m        = sum(ds_i * H_i)
reservoir_contact_m= sum(ds_i * R_i)
hard_rock_fraction = hard_rock_m / length_m
material_length[m] = sum(ds_i where material == m)
max_dls            = maximum approximate curvature measure
```

Also return final TVD, MD, horizontal displacement, candidate parameters, cumulative MD samples and optional depth/inclination profiles. Hard-rock exposure and curvature are **difficulty indicators**, not measured probabilities of accidents or a quantified operational risk model. Do not invent risk percentages, dollar savings, production barrels, or oil recovery rates.

A longer path can be cheaper if its per-meter rock difficulty is much lower. A path with greater contact can be more costly, and contact is not automatically equivalent to greater production.

### 8.2 Alternative selection

Compute all metrics first. Then independently select:

- **Shortest:** minimum length; tie-break by cost, then stable candidate ID.
- **Lowest cost:** minimum synthetic cost; tie-break by length, then stable candidate ID.
- **Maximum contact:** maximum reservoir contact; tie-break by cost, then stable candidate ID.

Use a documented rounding/tolerance (e.g. round objective metrics to 1e-6 before comparing) so symmetric routes do not switch due to insignificant floating-point noise. If one candidate wins several objectives, display it once with multiple labels. If fewer than three unique winners exist, optionally offer the best distinct non-dominated alternatives; never falsely label a second-best route as a global category winner. Report number of generated and feasible candidates. "Best" means best among the feasible candidates sampled by this planner.

### 8.3 Optional Pareto and custom preference model (P1)

A candidate is dominated if another is no worse in cost, length and contact and strictly better in at least one (minimize cost/length; maximize contact). Return nondominated alternatives if desired. For custom weights, normalize metrics across the **full feasible candidate set**, not just the three displayed winners. Normalize costs and lengths as `(x-min)/(max-min)`, contact loss as `(max-x)/(max-min)`; use zero if the range is zero. Minimize `wCost*costNorm + wLength*lengthNorm + wContact*contactLoss` with nonnegative weights summing to 1. Make weights and normalization explicit. This feature is optional; categorical objectives are sufficient for the MVP.

### 8.4 Recommendation explanation

The recommendation is a deterministic rule, not an LLM opinion. Explain it with actual differences:

```text
Recommended: Lowest cost
Estimated cost: 5,925 CU versus 8,224 CU for the shortest alternative.
This route is about 206 m longer but crosses approximately 571 m less hard rock.
Reservoir contact is about 477 m; the maximum-contact alternative offers about 825 m.
These are synthetic estimates, not operational advice.
```

Compute these comparisons from the response, never embed the example numbers in UI logic. When there is only one unique alternative, explain that it won all applicable objectives. When the shortest alternative is also the cheapest, show that fact. The user retains selection authority.

### 8.5 Default scenario reference results

A separate scratch calculation of the proposed curve family and midpoint integration yielded the following approximate results using the default rig, a 5 m sampling step and the demo curvature filter of 10 deg/30 m. These are sanity checks for implementation, **not** measurements from a completed application. Symmetric detours can tie; the stable ID rule determines their sign. Expect rounding differences.

| Alternative | Length (m) | Synthetic cost (CU) | Hard rock (m) | Reservoir contact (m) |
|---|---:|---:|---:|---:|
| Shortest | 2,558 | 8,224 | 571 | 442 |
| Lowest cost | 2,764 | 5,925 | 0 | 477 |
| Maximum contact | 2,962 | 6,464 | 0 | 825 |

Acceptance is primarily relational: shortest is shorter than lowest-cost; lowest-cost has lower cost than shortest; maximum-contact has higher contact than both. All three satisfy the demo geometric criteria. Do not adjust reported metrics to match the table if the implementation differs; investigate and explain numerical/model differences.

## 9. Software architecture

### 9.1 Stack and rationale

| Layer | Technology | Reason |
|---|---|---|
| Browser UI | React + TypeScript + Vite | Typed UI state, quick local development, familiar components. |
| 3D rendering | Three.js with React Three Fiber and Drei | Declarative scene, camera controls, picking, geometry and animation. |
| Backend | Python + FastAPI + Pydantic | Small stateless service with typed validation and generated API documentation. |
| Planner | Python standard library | Pure numerical and geometric functions; no dependency on AI or heavy scientific packages. |
| Tests | pytest; optional Vitest | Verify math and API separately from browser rendering. |
| Deployment | Local dev servers; optional Docker | Fast development; clear future deployment path. |

Keep one backend service and one frontend. This is a modular application, not a microservice architecture. No persistence is required for the core workflow; the frontend can export plans in a future iteration.

### 9.2 Data flow

```mermaid
flowchart TD
    U[Planner places rig] --> UI[React planning controls]
    UI -->|POST /api/v1/plans| API[FastAPI validation]
    API --> G[Candidate generation]
    G --> V[Geometry and feasibility checks]
    V --> M[Material integration and metric calculation]
    M --> R[Alternative selection]
    R -->|JSON geometry, metrics, diagnostics| UI
    UI --> S[Three.js scene]
    UI --> C[Comparison and recommendation panel]
    S --> P[Arc-length playback]
```

### 9.3 Backend responsibilities

- `scenario`: loads the known fixture and classifies a point into geological materials.
- `geometry`: vector functions, cubic evaluation, polyline integration, resampling and curvature.
- `planner`: enumerates and validates candidates, invokes metrics, selects objective winners.
- `models`: typed input/output contracts and finite/range validation.
- `api`: HTTP boundary, status codes, CORS or proxy integration, serialization and error mapping.

Planner functions accept ordinary model values and return data; they do not import FastAPI or access UI state. No global mutable plan, no request-local information stored globally. The scenario is read-only. Prefer small functions and data classes over unnecessary inheritance.

### 9.4 Frontend responsibilities

- Scene renders the canonical scenario, rig and returned sampled path coordinates.
- Planning controls handle rig location and objective changes.
- API client manages fetch, abort signals, typed responses and error messages.
- Planner state owns request revision, selected route, objective and result status.
- Decision support views display server metrics and client-side explanations using those metrics.
- Playback interpolates between cumulative-distance stations; it does not recompute the route or perform physics.

## 10. Suggested repository layout

```text
drillpath/
├── DESIGN.md
├── README.md
├── .gitignore
├── backend/
│   ├── requirements.txt
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py
│   │   ├── models.py
│   │   ├── scenario.py
│   │   ├── geometry.py
│   │   ├── metrics.py
│   │   ├── planner.py
│   │   └── data/default.json
│   └── tests/
│       ├── test_geometry.py
│       ├── test_metrics.py
│       ├── test_planner.py
│       └── test_api.py
└── frontend/
    ├── package.json
    ├── package-lock.json
    ├── vite.config.ts
    ├── index.html
    └── src/
        ├── main.tsx
        ├── App.tsx
        ├── styles.css
        ├── api/client.ts
        ├── types.ts
        ├── scene/
        │   ├── WorldScene.tsx
        │   ├── Geology.tsx
        │   ├── Rig.tsx
        │   ├── Trajectories.tsx
        │   ├── GroundPicker.tsx
        │   └── Playback.tsx
        └── components/
            ├── PlanningControls.tsx
            ├── ComparisonTable.tsx
            ├── Recommendation.tsx
            └── SceneLegend.tsx
```

Combine tiny modules where appropriate. This structure is a suggested separation of responsibilities, not a mandate to create empty files. Pin a mutually compatible dependency set and commit the frontend lockfile. Do not handwrite a lockfile.

## 11. REST API contract

Use a Vite dev proxy for `/api` requests to the local backend. Serve relative URLs from the frontend. If separate origins are used, restrict CORS to the actual local frontend origin instead of an unrestricted policy.

| Method | Path | Behavior |
|---|---|---|
| GET | `/api/v1/health` | Returns service readiness (simple process health). |
| GET | `/api/v1/scenarios/default` | Returns canonical scenario and allowed rig bounds. |
| POST | `/api/v1/plans` | Validates input and computes alternative trajectories synchronously. |
| GET | `/docs` | FastAPI-generated interactive documentation. |

### Request

```json
{
  "scenarioId": "synthetic-01",
  "rig": {"east": 200, "north": 800, "depth": 0}
}
```

Do not accept arbitrary world geometry, file uploads, URLs or unbounded search grids in P0. The server selects a known scenario by ID. Reject nonfinite values, unknown scenario, out-of-pad locations and nonzero depth. Restrict request size and parameter ranges. The objective is a frontend view preference because all category winners are returned at once.

### Response shape (illustrative excerpt; geometry shortened)

```json
{
  "scenarioId": "synthetic-01",
  "units": "m",
  "rig": {"east": 200, "north": 800, "depth": 0},
  "alternatives": [
    {
      "id": "k250-l2000-b0-h500-e2050",
      "categories": ["shortest"],
      "parameters": {"kickoffDepth": 250, "landingEast": 2000, "detourNorth": 0, "handle": 500, "endEast": 2050},
      "points": [{"east": 200, "north": 800, "depth": 0, "md": 0}],
      "metrics": {"lengthM": 2558.2, "tvdM": 1425, "costCU": 8223.7, "hardRockM": 571.4, "reservoirContactM": 441.7, "maxDlsDegPer30M": 0},
      "materialLengthsM": {}
    }
  ],
  "winners": {"shortest": "k250-l2000-b0-h500-e2050"},
  "diagnostics": {"candidateCount": 108, "feasibleCount": 54, "rejectedByReason": {}},
  "warnings": ["Synthetic model; not for operational well planning."]
}
```

The example above illustrates keys and types only; the shortened points, zero curvature, empty material breakdown, partial winners and empty rejection counts are placeholders, **not valid complete plan results**. The implemented endpoint must return every sampled point for each selected alternative, actual curvature and breakdown, all applicable winners and internally consistent diagnostics. Keep numeric values unrounded in the API; round only for presentation. Use camelCase consistently at the HTTP boundary (Pydantic aliases if desired).

### Error behavior

- `422`: invalid request fields or rig outside the permitted region.
- `404`: unknown scenario ID (or consistently use documented `422` for unsupported IDs).
- `200` with `alternatives: []`, `winners: {}` and rejection diagnostics: valid request but no candidate meets the demo constraints.
- `500`: unexpected server failure; log details server-side and present a generic error to users.

The operation is computationally stateless; POST expresses a request to compute a plan, not a persistent database resource. Do not claim it creates a stored record. Identical requests yield the same substantive result. Return only selected alternatives to keep JSON payloads small.

## 12. Implementing the 3D scene

### 12.1 Camera and rendering

1. Create the React Three Fiber `Canvas`, ambient/directional lights and a perspective camera looking diagonally down at the scene center.
2. Set camera near/far planes and orbit target appropriate for a 2 km-scale scene; optionally scale the entire world uniformly by `0.01` to improve working coordinate ergonomics.
3. Enable orbit controls with sensible distance limits and a Reset Camera button. Do not override camera position every frame.
4. Create ground grid at depth zero, visible rig placement pad, and a subtle coordinate/depth legend.
5. Render three semi-transparent depth-layer boxes with wireframe edges and optional visibility switches. Use `depthWrite=false` for translucent meshes where appropriate and test visibility from several camera angles. Use solid edges and labels to avoid ambiguity in transparent sorting.
6. Render the localized hard-rock and reservoir boxes from the API's extents; their position is the box center and their dimensions are max-minus-min. Use the same world transform as the trajectories.

### 12.2 Picking and rig placement

Use a dedicated ground plane/raycast target, not arbitrary intersection with the transparent boxes. Convert the picked render coordinate back into domain east/north, set depth to zero, validate the pad region, and update numeric controls. Distinguish pointer-down/up movement from a click, or disable orbit while explicitly placing the rig. Provide keyboard-accessible coordinate inputs as an alternative.

### 12.3 Trajectory rendering

- Use backend-returned stations converted through the common transform.
- Use a line implementation that supports practical screen-space width (e.g. Drei Line) or a tube following the polyline closely. A decorative interpolated spline must not misrepresent intersections.
- Assign category colors by actual winner IDs; if a route wins multiple categories, use one stable color and list every winning category.
- Mark KOP, landing point and endpoint if easily identifiable from the response parameters. Show a small marker at the final point.
- Hover/click selects a route, with matching table highlight. Selection is not equivalent to recommendation.
- Reuse geometry and dispose of obsolete geometry/materials when plans change; avoid creating new Three.js objects every render frame. Never use one mesh per sample for the whole trajectory when a single line suffices.

### 12.4 Playback

Playback is a visualization of a **planned** path. It does not predict actual drilling rate. Choose a fixed visual duration (e.g. 12 seconds for the full path); label progress as percent of planned distance, not drilling time. Store elapsed simulation time and use frame delta to advance. Calculate `targetMD = progress * points[-1].md`, locate the bracketing stations by binary search, and linearly interpolate position. Use the segment tangent for optional bit orientation. Pause freezes progress; reset returns to zero; stop when progress reaches 100%. Reset on path change and do not rebuild geometry every frame. Keep animation frame updates local to the scene to avoid unnecessary React rerenders.

## 13. Frontend state and resilience

Recommended state:

```ts
type Objective = 'shortest' | 'lowestCost' | 'maxContact';
type PlanStatus = 'idle' | 'loading' | 'ready' | 'stale' | 'empty' | 'error';
// Core state: scenario, rig, objective, plan, selectedRouteId, status, error.
// Playback state: elapsed, playing, selected plan revision.
```

- Use a monotonically increasing request ID or AbortController so a slow old request cannot overwrite results for a newly placed rig.
- Invalidate the displayed plan when coordinates change. Only allow playback for a ready plan matching current coordinates.
- Changing objectives recomputes the recommendation from `winners`; no extra API request is needed.
- Store selected route ID, not a second inconsistent copy of its metrics. Derive selected route from plan state.
- Handle failed fetch, non-2xx response, empty arrays and unexpected schema gracefully. Avoid assuming the presence of three alternatives.
- Format units and numeric precision consistently (whole meters/CU for comparison, one decimal if useful for DLS).
- Use table headings and buttons with accessible names; announce planning status and selection changes. Provide reduced-motion-friendly playback controls.

## 14. Testing and verification

Write tests against the pure planner before polishing the UI. Do not claim passing tests unless executed.

| Test | Expected result |
|---|---|
| Straight vertical segment 100 m | Length and TVD equal 100 m; curvature zero for collinear samples. |
| Horizontal segment 100 m in lower layer | Cost 250 CU, constant TVD. |
| Segment entirely inside hard-rock lens | Cost equals length times 7; no base-cost double count. |
| Segment entirely inside reservoir | Contact equals length. |
| Collinear and perpendicular vectors | Approximate dogleg matches known angle/spacing; no NaN. |
| Resampling a vertical + curved + lateral path | First/last point retained, cumulative MD increasing. |
| Candidate junction tangents | Build begins vertical and ends eastward; no abrupt direction discontinuity at junction. |
| Default scenario | Three distinct winners; expected qualitative cost/contact/length tradeoffs. |
| Repeated identical request | Stable IDs, ordering and metrics (within float tolerance). |
| Moved rig | Starts match new position, at least some generated geometry/metrics differ. |
| Bounds and curvature rejection | Infeasible geometry not offered; rejection count recorded. |
| Material accounting | Material lengths sum to total length; hard-rock and contact lengths do not exceed total. |
| Winner selection with duplicate winners | One route with multiple labels; no fabricated category. |
| All candidates rejected | Empty successful result and useful diagnostics. |
| API validation | Invalid coordinates, unknown scenario and nonfinite input rejected. |
| HTTP integration | Health, scenario and valid planning request return documented schemas. |

Run `python -m pytest -q` from the backend directory. For frontend, at minimum run `npm run build` and any configured typecheck/lint script. Open the app in a browser and manually verify rig placement, orbit, alternative selection, objective changes, playback, reset, backend error and recovery. Test a deliberately slow/stale request and smaller viewport if time permits. Browser visual behavior cannot be established by backend tests alone.

### Performance checks

Default plan should be responsive for a live demo; use a target of under 2 seconds on the development machine, not a guaranteed performance claim. Time repeated requests and record measured median and worst observed latency if useful. Avoid calling the planning endpoint on each mouse move. Use one geometry object per path and avoid frame-driven HTTP calls. Do not invent benchmark numbers.

## 15. Implementation sequence for an AI coding agent

Implement vertically, with a runnable checkpoint at each stage. Read this document before changing scope. Prefer verified correctness over extra features. Stop and report blockers rather than hiding failures behind mocked data.

### Stage 1 — Bootstrap

- Initialize repo, backend environment, Vite React TypeScript frontend and compatible 3D dependencies.
- Configure the frontend API proxy and health check. Confirm both servers launch.
- Write initial README, including Python/Node prerequisites and local commands.
- **Checkpoint:** frontend loads, backend `/docs` and health endpoint respond.

### Stage 2 — Build the planning core

- Create the canonical scenario JSON and typed domain models.
- Implement coordinate checks, material classification and cost calculation.
- Implement cubic trajectory construction, detour, sampling and curvature estimate.
- Enumerate the specified parameter grid, apply filters and select actual winners.
- Run geometry/metric tests and verify the default tradeoffs against Section 8.5.
- **Checkpoint:** a CLI/debug call returns real candidate metrics and paths, not hardcoded numbers.

### Stage 3 — Expose the API

- Implement the scenario and plan endpoints with explicit models.
- Add error responses, diagnostics, response serialization, tests.
- Verify using `/docs` or curl. Confirm changing the rig changes the response.
- **Checkpoint:** endpoint returns complete geometry and three correctly ranked alternatives for the default scenario.

### Stage 4 — Create the 3D scene

- Render ground, rig, geology and reservoir from the canonical scenario.
- Implement consistent coordinate transform, orbit camera and place-rig controls.
- Render the actual backend-provided trajectories; label and select alternatives.
- **Checkpoint:** all paths are visible, and moving the rig followed by Generate updates them.

### Stage 5 — Add decision support

- Create objective selector, comparison table, recommendation, material breakdown and warnings.
- Use actual computed differences to explain tradeoffs. Distinguish selected versus recommended.
- Implement loading, stale, error, empty and reset states.
- **Checkpoint:** selecting Lowest Cost versus Maximum Contact produces different highlighted candidates in the default scenario.

### Stage 6 — Add playback and finish

- Animate a marker using cumulative arc length, with play/pause/reset.
- Run tests, frontend build, browser smoke test and record what passed.
- Capture a real screenshot only after the app runs. Write final README with setup, demo script, math, limitations and AI-assisted development disclosure.
- Commit the working version. If time is short, skip Docker, deployment and all P1 features.
- **Checkpoint:** the demo can be presented locally without an external service or a paid API.

### Suggested timebox

| Time | Goal |
|---|---|
| 0–10 min | Bootstrap and fixture. |
| 10–25 min | Generate and test planner/API. |
| 25–40 min | Connect 3D scene and rig placement. |
| 40–50 min | Compare paths, recommendation and basic playback. |
| 50–60 min | Fix blockers, build/test, README, rehearse. |

This is a prioritization target for AI-assisted prototyping, not an estimate or guarantee that all features can be finished in an hour. If running late, drop playback first, then visual extras. If the API setup is the main blocker, a frontend-only implementation of the same pure planner is an acceptable fallback: document the architecture change, implement the algorithm only once, and do not claim a backend exists. Never replace computed paths or metrics with fixed decorative mockups without visibly marking them as mock data.

## 16. Local startup instructions (intended; validate after implementation)

Backend, from repo root:

```bash
cd backend
python -m venv .venv
source .venv/bin/activate  # macOS/Linux; Windows: .venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --reload --port 8000
```

Frontend, in a separate terminal:

```bash
cd frontend
npm ci                   # npm install on first scaffold if no lockfile exists
npm run dev
```

Open the URL printed by Vite (normally `http://localhost:5173`), and API docs at `http://localhost:8000/docs`. Example request once the API exists:

```bash
curl -X POST http://localhost:8000/api/v1/plans \
  -H 'Content-Type: application/json' \
  -d '{"scenarioId":"synthetic-01","rig":{"east":200,"north":800,"depth":0}}'
```

The backend requirements should include FastAPI, Uvicorn, Pydantic, pytest and httpx (for API tests); pin compatible versions after installation. No external API keys. The final README must reflect actual commands, paths and ports, not just this proposed setup.

## 17. Cloud readiness and realistic future work

### Near-term engineering extensions

- Containerize frontend and backend; deploy static assets and a stateless planning API behind a reverse proxy. Configure health checks, resource limits and structured logs.
- Persist versioned scenarios and plans in PostgreSQL if save/share becomes a real user requirement.
- Add background planning jobs and cancellation for larger searches; cache deterministic scenario/rig/constraint requests by a versioned hash.
- Add a real spatial index and exact segment-volume intersections if geology becomes more complex.
- Validate imported geological data, coordinate reference systems, units and provenance. Study Energistics WITSML for well and trajectory data interoperability rather than inventing compliance.

### Domain extensions requiring expertise

- Directional survey and minimum-curvature calculations, actual equipment-specific build/turn limits, uncertainty-aware anti-collision, geological uncertainty and hazard constraints.
- Torque/drag, hydraulics, casing and pressure design; time/cost models with validated inputs.
- Reservoir simulation and economic analysis before making claims about production or profitability.
- A more general constrained optimizer (e.g., direction-aware search or continuous optimization). Compare it to the parametric baseline with evidence.

These are future designs, not current project capabilities. Do not present a Dockerfile as proof of cloud deployment or the prototype as a complete SaaS product.

## 18. Interview demonstration and discussion

### 90-second demonstration

1. **0–15 seconds — Problem:** “I wanted to explore well planning as a constrained path-planning problem, drawing on my robotics and simulation experience.”
2. **15–35 seconds — Interaction:** show the synthetic 3D geology; place a rig and generate paths to the reservoir.
3. **35–60 seconds — Tradeoff:** compare shortest, lowest cost and maximum contact. Point to the hard-rock lens and explain why the detour can be cheaper. Change objectives.
4. **60–75 seconds — Software:** explain the frontend sends the start to a stateless API; the planner enumerates curves, validates them, samples geology and returns scored alternatives. Show `/docs` or a test if requested.
5. **75–90 seconds — Limitations:** “This is an AI-assisted proof of concept with synthetic geology and simplified geometric/cost models, not a validated drilling simulator. I would work with domain experts before using real engineering criteria.”

Only use the above claims if the corresponding components actually work. Ask the interviewer whether they would like to see the prototype; don't assume there will be time to screen-share. Keep a screenshot or README ready as a backup once you have generated them.

### Technical questions to practice

| Question | Explanation to understand |
|---|---|
| Why not simply take a straight line? | A shorter path may cross high-cost rock; vertical kickoff and smooth direction changes matter. |
| What algorithm did you implement? | Bounded deterministic enumeration of a parametric curve family, not global shortest path or A*. |
| How is cost calculated? | Approximate line integral of per-meter material costs using midpoint subsegments. |
| How is reservoir contact calculated? | Sum length of subsegments inside an oil-bearing region; no production prediction. |
| How do you ensure physically reasonable trajectories? | Geometric constraints, tangent-aligned sections and approximate curvature filter; not full physical feasibility. |
| Why does the camera not alter measured depth? | Domain coordinates are separate from visualization; one explicit transform. |
| Why FastAPI? | Typed boundary, generated API docs and independent testable planning logic. |
| Why no database? | The operation is stateless, and the MVP has no save/share requirement. |
| How would you scale? | Larger candidate workloads may need job queues, parallel computation, caching and indexing; measure first. |
| How did you test the implementation? | Discuss only executed tests, specific cases, and unresolved limitations. |
| What did you do versus AI? | State your actual product design, prompting, review, verification, debugging or modifications without claiming authorship of generated code. |

### Relevance to the internship posting

| Posting responsibility | DrillPath connection |
|---|---|
| Well planning and engineering | Interactive rig placement, target definition, directional trajectory visualization. |
| Operational decision support | Ranked alternatives and transparent, user-selectable objectives. |
| Software components/services/APIs | Stateless planner and typed REST boundary if implemented. |
| Prototyping | Small end-to-end proof of concept with a clear expansion path. |
| Testing/debugging/documentation | Pure functions, deterministic fixture, regression tests and documented assumptions. |
| Collaboration with domain experts | Explicitly identified engineering validation needs, not invented safety claims. |
| Cloud readiness | Stateless service architecture; deployment is future work unless actually completed. |
| Interoperability | Shared canonical schema; WITSML integration is a future extension, not implemented. |

## 19. Definition of done

- [ ] Application starts using documented commands.
- [ ] Default scene visibly contains ground, rig, geological layers, hard rock and reservoir.
- [ ] User places rig through scene or numeric coordinates.
- [ ] Planner computes trajectories from requested position, not a fixed set of visual shapes.
- [ ] Three distinct default alternatives satisfy relational metric checks.
- [ ] The scene and table use the same underlying geometry and metrics.
- [ ] Recommendation changes with objective and explains actual differences.
- [ ] Invalid/no-solution/stale states are handled without fabricated results.
- [ ] Playback works if included; it is labeled as planned-path visualization.
- [ ] Unit/API tests and frontend build run; results recorded honestly.
- [ ] README includes run instructions, algorithm, assumptions, sources and AI-assisted contribution disclosure.
- [ ] User can explain the algorithm and limitations without relying on an AI assistant during the interview.

## 20. References and terminology

These public resources motivate the domain concepts, not the prototype's synthetic numbers or architecture. The specific geometry, costs, threshold, user interface and search method above are original design choices for this project.

1. Halliburton, [COMPASS software](https://www.halliburton.com/en/products/engineers-desktop-suite/compass-software) — directional well path planning, survey management and anti-collision analysis.
2. Halliburton, [Digital Well Program Suite](https://www.halliburton.com/en/products/digital-well-program) — integrated well design and planning workflows.
3. Halliburton, [1-Click Design: Revolutionizing Digital Well Planning](https://www.halliburton.com/en/webinars/1-click-design-in-digital-well-program-a-new-revolution-in-well-planning) — describes engineering analysis, time and cost as parts of well planning.
4. Halliburton, [Well placement and planning](https://www.halliburton.com/en/well-construction/drilling/drilling-optimization-solutions/well-placement-planning) — surface and target locations, hazards and trajectory design.
5. SLB, [Defining Directional Drilling](https://www.slb.com/resource-library/oilfield-review/defining-series/defining-directional-drilling) — kickoff, directional surveys and curvature considerations.
6. SLB, [Dogleg glossary](https://glossary.slb.com/en/terms/d/dogleg.aspx) — directional curvature terminology and common units.
7. [Three.js documentation](https://threejs.org/docs/) — scene geometry, raycasting and camera controls.
8. [FastAPI documentation](https://fastapi.tiangolo.com/) — implementation reference for request models, validation and API documentation.

---

**Implementation instruction:** Build the P0 version as specified, make any deviations explicit, run tests and the frontend build, and report exactly what was implemented and what remains unverified. Do not add unrelated features until the core 3D planning and decision-support workflow is demonstrably functional.
