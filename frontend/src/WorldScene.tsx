import {
  Component,
  type ReactNode,
  useLayoutEffect,
  useMemo,
  useRef,
  useState,
} from "react";
import { Canvas, useFrame, useThree } from "@react-three/fiber";
import { Html, Line, OrbitControls } from "@react-three/drei";
import { Mesh, Vector3 } from "three";
import Geology from "./Geology";
import {
  type Point,
  type Route,
  type Scenario,
  type Station,
  routeColor,
} from "./types";

const position = (p: Point): [number, number, number] => [
  p.east,
  -p.depth,
  p.north,
];
function FitCamera() {
  const { camera, size } = useThree();
  useLayoutEffect(() => {
    // Preserve uniform world scale while fitting narrow mobile viewports.
    const factor = Math.max(1, size.height / size.width);
    camera.position.set(
      1200 + 2450 * factor,
      -750 + 2650 * factor,
      800 + 2850 * factor,
    );
    camera.lookAt(1200, -750, 800);
    camera.updateProjectionMatrix();
  }, [camera, size.width, size.height]);
  return null;
}
export function Rig({
  rig,
  label = "SURFACE RIG",
}: {
  rig: Point;
  label?: string;
}) {
  const beams = useMemo(() => {
    const corners = [
      [-40, -40],
      [40, -40],
      [40, 40],
      [-40, 40],
    ];
    return corners.map(
      ([x, z]) =>
        [
          [rig.east + x, 10, rig.north + z],
          [rig.east + x * 0.18, 240, rig.north + z * 0.18],
        ] as [number, number, number][],
    );
  }, [rig]);
  return (
    <group position={[0, -rig.depth, 0]}>
      <mesh position={[rig.east, 8, rig.north]}>
        <boxGeometry args={[130, 16, 110]} />
        <meshStandardMaterial color="#8c9da9" />
      </mesh>
      {beams.map((points, i) => (
        <Line key={i} points={points} color="#e5d6b7" lineWidth={3} />
      ))}
      {[60, 120, 180].map((y) => (
        <Line
          key={y}
          points={[
            [rig.east - 40 * (1 - y / 270), y, rig.north - 40 * (1 - y / 270)],
            [rig.east + 40 * (1 - y / 270), y, rig.north - 40 * (1 - y / 270)],
          ]}
          color="#e5d6b7"
          lineWidth={2}
        />
      ))}
      <Html position={[rig.east, 300, rig.north]} center>
        <span className="scene-label">{label}</span>
      </Html>
    </group>
  );
}
export function interpolate(stations: Station[], md: number): Point {
  let low = 0,
    high = stations.length - 1;
  while (low + 1 < high) {
    const mid = (low + high) >> 1;
    if (stations[mid].md < md) low = mid;
    else high = mid;
  }
  const a = stations[low],
    b = stations[high],
    t = Math.max(0, Math.min(1, (md - a.md) / (b.md - a.md)));
  return {
    east: a.east + (b.east - a.east) * t,
    north: a.north + (b.north - a.north) * t,
    depth: a.depth + (b.depth - a.depth) * t,
  };
}
function Bit({
  route,
  playing,
  onProgress,
  onFinish,
}: {
  route: Route;
  playing: boolean;
  onProgress: (p: number) => void;
  onFinish: () => void;
}) {
  const mesh = useRef<Mesh>(null),
    elapsed = useRef(0),
    last = useRef(-1);
  useFrame((_, delta) => {
    if (playing) elapsed.current = Math.min(12, elapsed.current + delta);
    const progress = elapsed.current / 12;
    const p = interpolate(route.points, progress * route.points.at(-1)!.md);
    mesh.current?.position.set(...position(p));
    const percent = Math.floor(progress * 100);
    if (percent !== last.current) {
      last.current = percent;
      onProgress(percent);
    }
    if (playing && progress === 1) onFinish();
  });
  return (
    <mesh ref={mesh} position={position(route.points[0])}>
      <sphereGeometry args={[22, 16, 16]} />
      <meshBasicMaterial color="white" />
    </mesh>
  );
}
function Path({
  route,
  selected,
  recommended,
  onSelect,
}: {
  route: Route;
  selected: boolean;
  recommended: boolean;
  onSelect: () => void;
}) {
  const points = useMemo(() => route.points.map(position), [route]);
  return (
    <group>
      <Line
        points={points}
        color={routeColor(route)}
        lineWidth={selected ? 3.5 : recommended ? 2.5 : 1.6}
        transparent
        opacity={1}
        depthWrite={false}
        depthTest={false}
        renderOrder={selected ? 20 : recommended ? 10 : 1}
        onClick={(e) => {
          e.stopPropagation();
          onSelect();
        }}
      />
      <mesh
        position={points.at(-1)}
        onClick={(e) => {
          e.stopPropagation();
          onSelect();
        }}
      >
        <sphereGeometry args={[selected ? 20 : 12, 12, 12]} />
        <meshBasicMaterial color={routeColor(route)} />
      </mesh>
      {selected && (
        <>
          <Html
            position={[
              route.points[0].east,
              -route.parameters.kickoffDepth,
              route.points[0].north,
            ]}
          >
            <span className="scene-label small">
              KOP {Math.round(route.parameters.kickoffDepth)} m
            </span>
          </Html>
          <mesh
            position={position(
              route.parameters.landing ?? route.points.at(-1)!,
            )}
          >
            <sphereGeometry args={[12, 12, 12]} />
            <meshBasicMaterial color="white" />
          </mesh>
        </>
      )}
    </group>
  );
}
export class SceneBoundary extends Component<
  { children: ReactNode; onUnavailable: () => void },
  { failed: boolean }
> {
  state = { failed: false };
  static getDerivedStateFromError() {
    return { failed: true };
  }
  componentDidCatch() {
    this.props.onUnavailable();
  }
  render() {
    return this.state.failed ? (
      <div className="scene-fallback">
        3D rendering is unavailable. Numeric controls, comparisons, and plan
        export remain available.
      </div>
    ) : (
      this.props.children
    );
  }
}
type Props = {
  scenario: Scenario;
  rig: Point;
  routes: Route[];
  selected?: Route;
  recommended?: string;
  placing: boolean;
  onPlace: (p: Point) => void;
  onSelect: (id: string) => void;
  playing: boolean;
  playbackKey: number;
  onProgress: (p: number) => void;
  onFinish: () => void;
  onUnavailable: () => void;
};
export default function WorldScene(props: Props) {
  const {
    scenario: s,
    rig,
    routes,
    selected,
    recommended,
    placing,
    onPlace,
    onSelect,
  } = props;
  const [scan, setScan] = useState(false);
  const [cutaway, setCutaway] = useState(false);
  const [heat, setHeat] = useState(false),
    [heatDepth, setHeatDepth] = useState(950);
  const [layers, setLayers] = useState(true),
    [cameraKey, setCameraKey] = useState(0);
  return (
    <div className="scene">
      <div className="scene-top">
        <div>
          <span className="eyebrow">GEOLOGY</span>
          <h2>Rock formations</h2>
        </div>
        <div className="scene-actions">
          <button
            disabled={heat || scan}
            onClick={() => setLayers(!layers)}
            aria-pressed={layers}
          >
            Layers {layers ? "on" : "off"}
          </button>
          <button
            disabled={!s.terrain}
            onClick={() => {
              setHeat(!heat);
              setScan(false);
            }}
            aria-pressed={heat}
          >
            Heatmap {heat ? "on" : "off"}
          </button>
          <button
            disabled={!s.terrain}
            onClick={() => {
              setScan(!scan);
              setHeat(false);
            }}
            aria-pressed={scan}
          >
            Layer scan {scan ? "on" : "off"}
          </button>
          <button
            disabled={heat || scan || !layers || !s.terrain}
            aria-pressed={cutaway}
            onClick={() => setCutaway(!cutaway)}
          >
            Cutaway {cutaway ? "on" : "off"}
          </button>
          <button onClick={() => setCameraKey((k) => k + 1)}>Home view</button>
        </div>
      </div>
      <SceneBoundary onUnavailable={props.onUnavailable}>
        <Canvas
          style={{ position: "absolute", inset: 0 }}
          key={cameraKey}
          camera={{
            position: [3650, 1900, 3650],
            fov: 45,
            near: 1,
            far: 20000,
          }}
          fallback={
            <div className="scene-fallback">
              WebGL unavailable. Use the numeric planning controls below.
            </div>
          }
        >
          <color attach="background" args={["#101923"]} />
          <ambientLight intensity={1.5} />
          <directionalLight position={[1000, 2500, 1000]} intensity={2} />
          <FitCamera />
          <OrbitControls
            makeDefault
            target={new Vector3(1200, -750, 800)}
            enabled={!placing}
            minDistance={700}
            maxDistance={9000}
          />
          <Geology
            s={s}
            layers={layers}
            heat={heat}
            scan={scan}
            cutaway={cutaway}
            depth={heatDepth}
            placing={placing}
            onPlace={onPlace}
          />
          <Rig rig={rig} />
          {[0, 450, 1050, 2000].map((depth) => (
            <Html key={depth} position={[0, -depth, 0]}>
              <span className="depth-label">{depth.toLocaleString()} m</span>
            </Html>
          ))}
          {routes.map((route) => (
            <Path
              key={route.id}
              route={route}
              selected={route.id === selected?.id}
              recommended={route.id === recommended}
              onSelect={() => onSelect(route.id)}
            />
          ))}
          {selected && (
            <Bit
              key={props.playbackKey + selected.id}
              route={selected}
              playing={props.playing}
              onProgress={props.onProgress}
              onFinish={props.onFinish}
            />
          )}
        </Canvas>
      </SceneBoundary>
      {heat && (
        <div className="heatmap-controls obstruction-legend">
          <strong>Vertical obstruction to reservoir depth</strong>
          <div>
            <span>
              <i className="clear-swatch" />
              Clear
            </span>
            <span>
              <i className="blocked-swatch" />
              Very hard rock in the way
            </span>
          </div>
        </div>
      )}
      {scan && (
        <div className="heatmap-controls">
          <label>
            Difficulty at depth <strong>{heatDepth} m</strong>
            <input
              aria-label="Layer scan depth"
              type="range"
              min="0"
              max="2000"
              step="10"
              value={heatDepth}
              onChange={(e) => setHeatDepth(Number(e.target.value))}
            />
          </label>
          <div className="heatmap-key">
            <span>Soft · 1.5</span>
            <span>Medium · 2</span>
            <span>Hard · 2.5</span>
            <span>Very hard · 7</span>
          </div>
          <small>CU/m · Same material rates used by the planner</small>
        </div>
      )}
      <div className="scene-bottom">
        <span>
          {placing
            ? "PLACEMENT MODE · Click anywhere on the terrain surface"
            : "DRAG TO ORBIT · SCROLL TO ZOOM · RIGHT DRAG TO PAN"}
        </span>
        <span>E / N / DEPTH · METERS · 1:1 SCALE</span>
      </div>
    </div>
  );
}
