import { useEffect, useRef, useState } from "react";
import { Canvas, useThree } from "@react-three/fiber";
import { Html, Line, OrbitControls } from "@react-three/drei";
import { Band, Surface, Feature, offset, surfaceDepth } from "./MidlandGeology";
import MidlandLabels from "./MidlandLabels";
import MidlandReview from "./MidlandReview";
import { streamPlan, getScenario, type PlanProgress } from "./api";
import BuildingPaths from "./BuildingPaths";
import PlanningControls from "./PlanningControls";
import OptimizationResults from "./OptimizationResults";
import { defaultOptimizationSettings, colors } from "./types";
import {
  fmt,
  labels,
  routeColor,
  type Plan,
  type Point,
  type Route,
  type Scenario,
} from "./types";
import DraggableRig from "./DraggableRig";
import { SceneBoundary } from "./WorldScene";
const FT = 0.3048;
const ft = (n: number) => fmt(n / FT, 1);
const pos = (p: Point): [number, number, number] => [p.east, -p.depth, p.north];
function CameraView({ surface, s }: { surface: boolean; s: Scenario }) {
  const { camera, invalidate, size } = useThree();
  const fittedScenario = useRef<string>();
  useEffect(() => {
    if (fittedScenario.current === s.id) return;
    fittedScenario.current = s.id;
    const east = (s.bounds.east[0] + s.bounds.east[1]) / 2,
      north = (s.bounds.north[0] + s.bounds.north[1]) / 2;
    const extent = Math.max(
      s.bounds.east[1] - s.bounds.east[0],
      s.bounds.north[1] - s.bounds.north[0],
    );
    const distance =
      extent * (surface ? 1.1 : 1.55) * Math.max(1, size.height / size.width);
    const depth = surface ? 0 : -1300;
    camera.position.set(
      east + distance * 0.65,
      depth + distance * 0.5,
      north + distance * 0.57,
    );
    camera.lookAt(east, depth, north);
    camera.updateProjectionMatrix();
    invalidate();
  }, [camera, invalidate, surface, s, size.width, size.height]);
  return null;
}
function Projection({
  routes,
  selected,
  onSelect,
  s,
  kind,
}: {
  routes: Route[];
  selected?: Route;
  onSelect: (id: string) => void;
  s: Scenario;
  kind: "section" | "plan" | "dls";
}) {
  const title =
    kind === "section"
      ? "Vertical section · TVD vs departure (ft)"
      : kind === "plan"
        ? "Plan view · easting / northing (ft)"
        : "DLS (°/100 ft) vs MD (ft)";
  const coords = (p: Route["points"][number], r: Route): [number, number] =>
    kind === "section"
      ? [
          Math.hypot(p.east - r.points[0].east, p.north - r.points[0].north) /
            FT,
          p.depth / FT,
        ]
      : kind === "plan"
        ? [p.east / FT, p.north / FT]
        : [p.md / FT, p.dlsDegPer100Ft ?? 0];
  const limits =
    kind === "section"
      ? [0, 10000, 0, 10000]
      : kind === "plan"
        ? [
            s.bounds.east[0] / FT,
            s.bounds.east[1] / FT,
            s.bounds.north[0] / FT,
            s.bounds.north[1] / FT,
          ]
        : [0, 18000, 0, 9];
  const xy = (v: [number, number]) => [
    48 + ((v[0] - limits[0]) / (limits[1] - limits[0])) * 380,
    kind === "section"
      ? 25 + (v[1] / 10000) * 205
      : 230 - ((v[1] - limits[2]) / (limits[3] - limits[2])) * 205,
  ];
  return (
    <figure className="mid-chart">
      <figcaption>{title}</figcaption>
      <svg viewBox="0 0 460 270" role="img" aria-label={title}>
        {[0, 0.25, 0.5, 0.75, 1].map((t) => (
          <g key={t}>
            <path
              d={`M48 ${25 + t * 205}H428 M${48 + t * 380} 25V230`}
              stroke="#344757"
            />
            <text x="3" y={29 + t * 205}>
              {fmt(
                kind === "section"
                  ? t * 10000
                  : limits[3] - t * (limits[3] - limits[2]),
              )}
            </text>
            <text x={40 + t * 380} y="250">
              {fmt(limits[0] + t * (limits[1] - limits[0]))}
            </text>
          </g>
        ))}
        {kind === "section" &&
          selected &&
          [-30, 30].map((d) => (
            <polyline
              key={d}
              fill="none"
              stroke="#6bc6ad"
              strokeDasharray="3 3"
              points={selected.points
                .filter((p) => p.phase === "lateral")
                .map((p) =>
                  xy([
                    Math.hypot(
                      p.east - selected.points[0].east,
                      p.north - selected.points[0].north,
                    ) / FT,
                    8500 + offset(s, p.east, p.north) / FT + d,
                  ]).join(","),
                )
                .join(" ")}
            />
          ))}
        {routes.map((r) => (
          <polyline
            key={r.id}
            fill="none"
            stroke={routeColor(r)}
            strokeWidth={r.id === selected?.id ? 3 : 1.3}
            points={r.points.map((p) => xy(coords(p, r)).join(",")).join(" ")}
            onClick={() => onSelect(r.id)}
          />
        ))}
        {kind === "plan" && (
          <text x="390" y="20">
            N ↑
          </text>
        )}
      </svg>
    </figure>
  );
}
export default function Midland() {
  const [s, setS] = useState<Scenario>();
  const [rig, setRig] = useState({ east: "0", north: "0" });
  const [plan, setPlan] = useState<Plan>();
  const [settings, setSettings] = useState(defaultOptimizationSettings);
  const [visibility, setVisibility] = useState({
    simple: true,
    lowestCost: true,
    maxContact: true,
    reference: false,
    smoothed: true,
    rejected: false,
    corridor: false,
  });
  const [selectedId, setSelected] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const [progress, setProgress] = useState<PlanProgress>();
  const [layers, setLayers] = useState(true);
  const [showLabels, setShowLabels] = useState(true);
  const [formation, setFormation] = useState("Wolfcamp B");
  const [slice, setSlice] = useState(0);
  const [placing, setPlacing] = useState(false);
  const [surfaceView, setSurfaceView] = useState(false);
  const [terrainChoice, setTerrainChoice] = useState({
    seed: 0,
    shape: "rolling",
  });
  const [terrainLoading, setTerrainLoading] = useState(true);
  const [seedInput, setSeedInput] = useState("0");
  const active = useRef<AbortController>();
  const revision = useRef(0);
  useEffect(() => {
    const c = new AbortController();
    setTerrainLoading(true);
    getScenario(
      c.signal,
      `midland?seed=${terrainChoice.seed}&shape=${terrainChoice.shape}`,
    )
      .then((value) => {
        if (!value.hasOil) {
          const next = (terrainChoice.seed + 1) % 2147483648;
          setTerrainChoice({ ...terrainChoice, seed: next });
          setSeedInput(String(next));
          return;
        }
        setS(value);
        setTerrainLoading(false);
      })
      .catch((e) => {
        if (e.name !== "AbortError") {
          setError(e.message);
          setTerrainLoading(false);
        }
      });
    return () => {
      c.abort();
      active.current?.abort();
    };
  }, [terrainChoice]);
  const invalidate = () => {
    revision.current++;
    active.current?.abort();
    setLoading(false);
    setProgress(undefined);
    setPlan(undefined);
    setError("");
  };
  const p = {
    east: Number(rig.east) * FT,
    north: Number(rig.north) * FT,
    depth: s
      ? surfaceDepth(s, Number(rig.east) * FT, Number(rig.north) * FT)
      : 0,
  };
  const valid =
    !!s &&
    !terrainLoading &&
    (["east", "north"] as const).every(
      (k) =>
        rig[k].trim() !== "" &&
        Number.isFinite(p[k]) &&
        p[k] >= s.bounds[k][0] &&
        p[k] <= s.bounds[k][1],
    );
  const changeTerrain = (shape: string, seed: number) => {
    invalidate();
    setS(undefined);
    setSelected("");
    setPlacing(false);
    setTerrainLoading(true);
    setTerrainChoice({ shape, seed });
    setSeedInput(String(seed));
  };
  const randomSeed = () => {
    const value = crypto.getRandomValues(new Uint32Array(1))[0] % 2147483648;
    return value === terrainChoice.seed ? (value + 1) % 2147483648 : value;
  };
  const resetWorld = () => {
    setRig({ east: "0", north: "0" });
    setSlice(0);
    setSurfaceView(false);
    changeTerrain(terrainChoice.shape, randomSeed());
  };
  const generate = async () => {
    if (!s || !valid) return;
    invalidate();
    const id = revision.current;
    const c = new AbortController();
    active.current = c;
    setLoading(true);
    try {
      const result = await streamPlan(
        s.id,
        p,
        c.signal,
        (update) => {
          if (id !== revision.current) return;
          setProgress((previous) => ({
            ...update,
            candidates: update.candidates.length
              ? [...(previous?.candidates ?? []), ...update.candidates]
              : (previous?.candidates ?? []),
            paths: update.paths.map((path) => {
              const existing = previous?.paths.find(
                (p) => p.category === path.category && p.id === path.id,
              );
              return existing ?? path;
            }),
          }));
        },
        settings,
      );
      if (id !== revision.current) return;
      setPlan(result);
      setSurfaceView(false);
      setSelected(result.winners.lowestCost ?? "");
    } catch (e) {
      if (
        id === revision.current &&
        e instanceof Error &&
        e.name !== "AbortError"
      )
        setError(e.message);
    } finally {
      if (id === revision.current) setLoading(false);
    }
  };
  const routes = [...(plan?.alternatives ?? [])].sort(
      (a, b) => a.metrics.costCU - b.metrics.costCU,
    ),
    selected = routes.find((r) => r.id === selectedId);
  const objectiveLabel = (category: "simple" | "lowestCost" | "maxContact") =>
    labels[category];
  const comparison = (["simple", "lowestCost", "maxContact"] as const).flatMap(
    (category) => {
      const route = routes.find((r) => r.id === plan?.winners[category]);
      return route ? [{ category, route }] : [];
    },
  );
  return (
    <main className="midland">
      <div className="mid-workspace">
        <aside className="mid-sidebar" aria-label="Planning controls">
          <PlanningControls
            value={settings}
            onChange={(next) => {
              invalidate();
              setSettings(next);
            }}
          />
          <div className="mid-controls">
            <button
              onClick={generate}
              disabled={!valid || loading || s?.hasOil === false}
            >
              {loading ? "Evaluating trajectories…" : "Generate trajectories"}
            </button>
            {loading && (
              <div role="status" className="hint">
                Building routes · {progress?.checked ?? 0} checked ·{" "}
                {progress?.feasible ?? 0} feasible
                <br />
                {progress?.phase ?? "Starting search"}
                <br />
                Gray: tested paths ·{" "}
                <span style={{ color: colors.simple }}>
                  Blue: {labels.simple}
                </span>{" "}
                ·{" "}
                <span style={{ color: colors.lowestCost }}>
                  Green: {labels.lowestCost}
                </span>{" "}
                ·{" "}
                <span style={{ color: colors.maxContact }}>
                  Orange: {labels.maxContact}
                </span>
              </div>
            )}
            <button
              onClick={() => {
                invalidate();
                setRig({ east: "0", north: "0" });
                setPlacing(false);
              }}
            >
              Center rig
            </button>
          </div>
          <div className="mid-controls terrain-controls">
            <label>
              Terrain shape
              <select
                aria-label="Terrain shape"
                value={terrainChoice.shape}
                onChange={(e) =>
                  changeTerrain(e.target.value, terrainChoice.seed)
                }
              >
                <option value="rolling">Rolling scrubland</option>
                <option value="ridges">High ridges and valleys</option>
                <option value="flat">Nearly flat plain</option>
              </select>
            </label>
            <button
              disabled={terrainLoading}
              onClick={() => changeTerrain(terrainChoice.shape, randomSeed())}
            >
              New terrain shape
            </button>
            <label>
              Seed
              <input
                aria-label="Terrain seed"
                type="number"
                min="0"
                max="2147483647"
                value={seedInput}
                onChange={(e) => setSeedInput(e.target.value)}
              />
            </label>
            <button
              disabled={
                terrainLoading ||
                !seedInput.trim() ||
                !Number.isInteger(Number(seedInput)) ||
                Number(seedInput) < 0 ||
                Number(seedInput) >= 2147483648
              }
              onClick={() =>
                changeTerrain(terrainChoice.shape, Number(seedInput))
              }
            >
              Load seed
            </button>
            <span>
              Terrain seed: {terrainChoice.seed} · grass / sand / dirt surface
            </span>
          </div>
          <button
            className="reset-world"
            onClick={resetWorld}
            disabled={terrainLoading}
          >
            Reset world
          </button>
          <div className="oil-legend">
            <strong>
              {s?.hasOil
                ? "Oil: present"
                : terrainLoading
                  ? "Loading…"
                  : "Oil: none"}
            </strong>
            <span>
              {s?.hasOil
                ? "Wolfcamp B · oil-bearing rock"
                : "This terrain has no oil target."}
            </span>
          </div>
          {error && <p role="alert">{error}</p>}
          <p role="status" hidden={loading}>
            {terrainLoading
              ? "Loading terrain…"
              : s?.hasOil === false
                ? "No oil target in this terrain. Generate another terrain to plan a well."
                : loading
                  ? "Computing geometry…"
                  : plan
                    ? `${routes.length} distinct winners · ${plan.diagnostics.feasibleCount}/${plan.diagnostics.candidateCount} feasible candidates`
                    : "Generate a plan for the current rig."}
          </p>
          {s && (
            <details className="mid-view-controls">
              <summary>Map view</summary>
              <div className="mid-controls">
                {(
                  [
                    ["simple", labels.simple],
                    ["lowestCost", labels.lowestCost],
                    ["maxContact", labels.maxContact],
                    ["reference", "Search branches"],
                    ["smoothed", "Validated trajectories"],
                    ["rejected", "Rejected completed paths"],
                  ] as const
                ).map(([key, label]) => (
                  <label key={key}>
                    <input
                      type="checkbox"
                      checked={visibility[key]}
                      onChange={(e) =>
                        setVisibility({
                          ...visibility,
                          [key]: e.target.checked,
                        })
                      }
                    />
                    {label}
                  </label>
                ))}
                <label>
                  <input
                    type="checkbox"
                    checked={layers}
                    onChange={(e) => setLayers(e.target.checked)}
                  />
                  Layers
                </label>
                <label>
                  <input
                    type="checkbox"
                    checked={showLabels}
                    onChange={(e) => setShowLabels(e.target.checked)}
                  />
                  Labels
                </label>
                <label>
                  Highlight formation
                  <select
                    aria-label="Highlight formation"
                    value={formation}
                    onChange={(e) => setFormation(e.target.value)}
                  >
                    {s.layers.map((l) => (
                      <option key={l.id}>{l.id}</option>
                    ))}
                  </select>
                </label>
                <label>
                  Hide layers above TVD {slice} ft
                  <input
                    aria-label="Midland depth slice"
                    type="range"
                    min="0"
                    max="9900"
                    step="50"
                    value={slice}
                    onChange={(e) => setSlice(+e.target.value)}
                  />
                </label>
                <span>
                  {s.hasOil ? "Oil • green · " : ""}Costly bed • rust
                  (drillable)
                </span>
              </div>
              <div className="formation-key">
                {s.layers.map((l) => (
                  <button
                    key={l.id}
                    onClick={() => setFormation(l.id)}
                    aria-pressed={formation === l.id}
                  >
                    <i style={{ background: l.color ?? "#a89b7a" }} />
                    {l.id}
                  </button>
                ))}
              </div>
            </details>
          )}
        </aside>
        <section className="mid-map-column" aria-label="Map and results">
          {s ? (
            <>
              <div className="mid-scene">
                <SceneBoundary onUnavailable={() => {}}>
                  <Canvas
                    gl={{ antialias: true }}
                    frameloop="demand"
                    camera={{
                      position: [4800, 2100, 5200],
                      near: 1,
                      far: 30000,
                      fov: 45,
                    }}
                    fallback={
                      <p>
                        WebGL unavailable; use survey and projection views
                        below.
                      </p>
                    }
                  >
                    <color attach="background" args={["#101923"]} />
                    <ambientLight intensity={1.7} />
                    <directionalLight
                      position={[1200, 2500, -500]}
                      intensity={2}
                    />
                    <CameraView surface={surfaceView} s={s} />
                    <OrbitControls
                      makeDefault
                      enableDamping={false}
                      enabled={!placing}
                      target={[
                        (s.bounds.east[0] + s.bounds.east[1]) / 2,
                        surfaceView ? 0 : -1300,
                        (s.bounds.north[0] + s.bounds.north[1]) / 2,
                      ]}
                    />
                    {layers &&
                      s.layers.map(
                        (l) =>
                          l.maxDepth / FT >= slice && (
                            <group key={l.id}>
                              <Band
                                s={s}
                                top={Math.max(l.minDepth, slice * FT)}
                                base={l.maxDepth}
                                color={l.color ?? "#a89b7a"}
                                selected={formation === l.id}
                              />
                              {[0.25, 0.5, 0.75].map((f) => (
                                <Line
                                  key={f}
                                  points={Array.from({ length: 41 }, (_, j) => {
                                    const e =
                                      s.bounds.east[0] +
                                      ((s.bounds.east[1] - s.bounds.east[0]) *
                                        j) /
                                        40;
                                    return [
                                      e,
                                      -(
                                        l.minDepth +
                                        (l.maxDepth - l.minDepth) * f
                                      ) - offset(s, e, s.bounds.north[0]),
                                      s.bounds.north[0],
                                    ] as [number, number, number];
                                  })}
                                  color="#9b927e"
                                  transparent
                                  opacity={0.25}
                                  lineWidth={0.5}
                                />
                              ))}
                            </group>
                          ),
                      )}
                    {[...s.costlyBeds, ...s.oilPatches].map((body) => (
                      <Feature
                        key={body.id}
                        s={s}
                        body={body}
                        oil={s.oilPatches.includes(body)}
                      />
                    ))}
                    {s.prohibitedRegions.map((region, index) => {
                      const center: [number, number, number] = [
                        (region.east[0] + region.east[1]) / 2,
                        -(region.depth[0] + region.depth[1]) / 2,
                        (region.north[0] + region.north[1]) / 2,
                      ];
                      return (
                        <group key={index} name="prohibited-region">
                          <mesh position={center}>
                            <boxGeometry
                              args={[
                                region.east[1] - region.east[0],
                                region.depth[1] - region.depth[0],
                                region.north[1] - region.north[0],
                              ]}
                            />
                            <meshBasicMaterial
                              color="#ff6464"
                              wireframe
                              depthTest
                              depthWrite={false}
                            />
                          </mesh>
                          {showLabels && (
                            <Html position={center} center>
                              <span className="scene-label">No drill</span>
                            </Html>
                          )}
                        </group>
                      );
                    })}
                    <Surface s={s} placing={false} onPlace={() => {}} />
                    {Array.from({ length: 60 }, (_, i) => {
                      const east = s.bounds.east[0] + ((i * 317 + 137) % 1200),
                        north = 200 + ((i * 619) % 2850);
                      return (
                        <mesh
                          key={i}
                          position={[
                            east,
                            -surfaceDepth(s, east, north) + 2,
                            north,
                          ]}
                        >
                          <coneGeometry args={[5, 5, 5]} />
                          <meshStandardMaterial color="#727b48" />
                        </mesh>
                      );
                    })}
                    {showLabels && (
                      <MidlandLabels s={s} layers={layers} slice={slice} />
                    )}
                    {valid && (
                      <DraggableRig
                        s={s}
                        rig={p}
                        onDragging={setPlacing}
                        onMove={(point) => {
                          invalidate();
                          setRig({
                            east: String(point.east / FT),
                            north: String(point.north / FT),
                          });
                        }}
                      />
                    )}
                    <Line
                      points={[
                        [500, 10, 150],
                        [500, 10, 450],
                      ]}
                      color="white"
                    />
                    <Html position={[500, 10, 480]}>
                      <span className="scene-label">N ↑ · 984 ft</span>
                    </Html>
                    {["surface", 2500, 5000, 7500, "bottom"].map((tick) => {
                      const north = s.bounds.north[1];
                      const depthAt = (east: number) =>
                        tick === "surface"
                          ? surfaceDepth(s, east, north)
                          : tick === "bottom"
                            ? s.layers[s.layers.length - 1].maxDepth +
                              offset(s, east, north)
                            : Number(tick) * FT;
                      const depth = depthAt(s.bounds.east[0]);
                      return (
                        <group key={tick} name="depth-dimension">
                          <Line
                            points={Array.from({ length: 49 }, (_, i) => {
                              const east =
                                s.bounds.east[0] +
                                ((s.bounds.east[1] - s.bounds.east[0]) * i) /
                                  48;
                              return [east, -depthAt(east), north] as [
                                number,
                                number,
                                number,
                              ];
                            })}
                            color="#53616e"
                          />
                          <Html position={[s.bounds.east[0], -depth, north]}>
                            <span className="depth-label">
                              {fmt(depth / FT)} ft TVD
                            </span>
                          </Html>
                        </group>
                      );
                    })}
                    {loading && progress && (
                      <BuildingPaths
                        progress={progress}
                        visibility={visibility}
                      />
                    )}
                    {!loading && plan?.optimization && (
                      <BuildingPaths
                        visibility={{ ...visibility, smoothed: false }}
                        progress={{
                          type: "progress",
                          checked: plan.diagnostics.candidateCount,
                          feasible: plan.diagnostics.feasibleCount,
                          phase: "Complete",
                          paths: [],
                          candidates: plan.optimization.paths,
                        }}
                      />
                    )}
                    {comparison
                      .filter(
                        ({ category }) =>
                          visibility[category] && visibility.smoothed,
                      )
                      .map(({ category, route: r }) => {
                        const shared = r.categories.length > 1;
                        return (
                          <group
                            key={category}
                            name={
                              shared
                                ? "shared-objective-route"
                                : "objective-route"
                            }
                          >
                            <Line
                              points={r.points.map(pos)}
                              color={colors[category]}
                              lineWidth={
                                shared
                                  ? { simple: 7, lowestCost: 5, maxContact: 2 }[
                                      category
                                    ]
                                  : r.id === selectedId
                                    ? 4
                                    : 3
                              }
                              dashed={shared && category === "maxContact"}
                              dashSize={45}
                              gapSize={30}
                              depthTest
                              depthWrite
                              onClick={(e) => {
                                e.stopPropagation();
                                setSelected(r.id);
                              }}
                            />
                          </group>
                        );
                      })}
                    {selected &&
                      [
                        [
                          "KOP",
                          selected.points[
                            Math.max(
                              0,
                              selected.points.findIndex(
                                (p) => p.inclinationDeg! > 1e-7,
                              ) - 1,
                            )
                          ],
                        ],
                        ["Heel", selected.parameters.landing!],
                        ["TD", selected.points.at(-1)!],
                      ].map(([name, point]) => (
                        <Html
                          key={name as string}
                          position={pos(point as Point)}
                        >
                          <span className="scene-label">{name as string}</span>
                        </Html>
                      ))}
                  </Canvas>
                </SceneBoundary>
              </div>
            </>
          ) : (
            <div className="mid-scene scene-placeholder">Loading terrain…</div>
          )}
          {plan && (
            <OptimizationResults
              plan={plan}
              selected={selectedId}
              onSelect={setSelected}
            />
          )}
          {s && routes.length > 0 && (
            <div className="mid-projections">
              {(["section", "plan", "dls"] as const).map((kind) => (
                <Projection
                  key={kind}
                  s={s}
                  routes={routes.filter(
                    (r) =>
                      r.categories.some(
                        (c) => c !== "shortest" && visibility[c],
                      ) && visibility.smoothed,
                  )}
                  selected={selected}
                  onSelect={setSelected}
                  kind={kind}
                />
              ))}
            </div>
          )}
          {selected && (
            <>
              <p>Lateral window occupancy · green = inside · red = outside</p>
              <div className="occupancy" aria-label="Lateral target occupancy">
                {selected.points
                  .filter((p) => p.phase === "lateral")
                  .map((p, i) => (
                    <i
                      key={i}
                      style={{ background: p.inZone ? "#68dfb2" : "#e87567" }}
                      title={`MD ${ft(p.md)} ft: ${p.inZone ? "in" : "out"}`}
                    />
                  ))}
              </div>
              <details>
                <summary>
                  Survey stations · {selected.id} · minimum curvature
                </summary>
                <div className="mid-table station-table">
                  <table>
                    <thead>
                      <tr>
                        {[
                          "MD ft",
                          "Inclination °",
                          "Azimuth ° clockwise from N",
                          "TVD ft",
                          "North ft",
                          "East ft",
                          "DLS °/100 ft",
                          "Section",
                        ].map((t) => (
                          <th key={t}>{t}</th>
                        ))}
                      </tr>
                    </thead>
                    <tbody>
                      {selected.points.map((p) => (
                        <tr key={p.md}>
                          <td>{ft(p.md)}</td>
                          <td>{fmt(p.inclinationDeg!, 2)}</td>
                          <td>{fmt(p.azimuthDeg!, 2)}</td>
                          <td>{ft(p.depth)}</td>
                          <td>{ft(p.north)}</td>
                          <td>{ft(p.east)}</td>
                          <td>{fmt(p.dlsDegPer100Ft!, 2)}</td>
                          <td>{p.phase}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </details>
            </>
          )}
          {s && plan && comparison.length > 0 && (
            <MidlandReview
              s={s}
              plan={plan}
              entries={comparison.map((entry) => ({
                ...entry,
                label: objectiveLabel(entry.category),
              }))}
            />
          )}
        </section>
      </div>
    </main>
  );
}
