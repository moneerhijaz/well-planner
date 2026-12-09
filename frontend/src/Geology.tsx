import { useEffect, useMemo } from "react";
import {
  BufferGeometry,
  Float32BufferAttribute,
  DoubleSide,
  Color,
} from "three";
import { Html } from "@react-three/drei";
import {
  type Scenario,
  type Point,
  type RockBody,
  materialNames,
} from "./types";
import {
  horizonDepth,
  surfacePoint,
  radialScale,
  difficultyAt,
  obstructionAt,
} from "./terrain";

import { formationGeometry, groundGeometry } from "./formationGeometry";
const heatColors = ["#3278a6", "#d2ad4c", "#df783d"];
export function heatColor(rate: number) {
  return new Color(
    rate >= 7
      ? "#ee3d35"
      : rate >= 2.5
        ? heatColors[2]
        : rate >= 2
          ? heatColors[1]
          : heatColors[0],
  );
}
function Formation({
  s,
  layer,
  cutaway,
}: {
  s: Scenario;
  layer: number;
  cutaway: boolean;
}) {
  const geometry = useMemo(
    () => formationGeometry(s, layer, cutaway),
    [s, layer, cutaway],
  );
  useEffect(() => () => geometry.dispose(), [geometry]);
  return (
    <mesh name={"formation-" + layer} geometry={geometry}>
      <meshBasicMaterial vertexColors side={DoubleSide} />
    </mesh>
  );
}
function Ground({
  s,
  cutaway,
  placing,
  onPlace,
  invisible = false,
}: {
  s: Scenario;
  cutaway: boolean;
  placing: boolean;
  onPlace: (p: Point) => void;
  invisible?: boolean;
}) {
  const geometry = useMemo(() => groundGeometry(s, cutaway), [s, cutaway]);
  useEffect(() => () => geometry.dispose(), [geometry]);
  return (
    <mesh
      name="ground-cover"
      geometry={geometry}
      onClick={
        placing
          ? (e) => {
              e.stopPropagation();
              onPlace(
                surfacePoint(
                  s,
                  Math.max(0, Math.min(2400, Math.round(e.point.x))),
                  Math.max(0, Math.min(1600, Math.round(e.point.z))),
                ),
              );
            }
          : undefined
      }
    >
      <meshBasicMaterial
        vertexColors
        side={DoubleSide}
        transparent={invisible}
        opacity={invisible ? 0 : 1}
        depthWrite={!invisible}
        polygonOffset
        polygonOffsetFactor={-2}
        polygonOffsetUnits={-4}
      />
    </mesh>
  );
}
function Body({
  body,
  reservoir,
  heat,
}: {
  body: RockBody;
  reservoir?: boolean;
  heat: boolean;
}) {
  const geometry = useMemo(() => {
    const points: number[] = [],
      indices: number[] = [],
      nlat = 28,
      nlon = 48;
    for (let j = 0; j <= nlat; j++)
      for (let i = 0; i <= nlon; i++) {
        const theta = (j / nlat) * Math.PI,
          phi = (i / nlon) * Math.PI * 2;
        const x = Math.sin(theta) * Math.cos(phi),
          y = Math.sin(theta) * Math.sin(phi),
          z = Math.cos(theta),
          r = radialScale(x, y, z, body);
        points.push(
          body.center.east + x * r * body.radii.east,
          -body.center.depth - z * r * body.radii.depth,
          body.center.north + y * r * body.radii.north,
        );
      }
    for (let j = 0; j < nlat; j++)
      for (let i = 0; i < nlon; i++) {
        const a = j * (nlon + 1) + i,
          b = a + 1,
          c = a + nlon + 2,
          d = a + nlon + 1;
        indices.push(a, b, c, a, c, d);
      }
    const geo = new BufferGeometry();
    geo.setAttribute("position", new Float32BufferAttribute(points, 3));
    geo.setIndex(indices);
    geo.computeVertexNormals();
    return geo;
  }, [body]);
  useEffect(() => () => geometry.dispose(), [geometry]);
  return (
    <mesh geometry={geometry}>
      <meshBasicMaterial
        color={reservoir ? "#43b7a2" : heat ? "#ee3d35" : "#a56349"}
        side={DoubleSide}
      />
    </mesh>
  );
}
function HeatSlice({ s, depth }: { s: Scenario; depth: number }) {
  const geometry = useMemo(() => {
    const positions: number[] = [],
      colors: number[] = [],
      step = 40;
    for (let x = 0; x < 2400; x += step)
      for (let z = 0; z < 1600; z += step) {
        const rate = difficultyAt(s, {
          east: x + step / 2,
          north: z + step / 2,
          depth,
        });
        if (rate === null) continue;
        const color = heatColor(rate);
        for (const [dx, dz] of [
          [0, 0],
          [step, step],
          [step, 0],
          [0, 0],
          [0, step],
          [step, step],
        ]) {
          positions.push(x + dx, -depth, z + dz);
          colors.push(color.r, color.g, color.b);
        }
      }
    const geo = new BufferGeometry();
    geo.setAttribute("position", new Float32BufferAttribute(positions, 3));
    geo.setAttribute("color", new Float32BufferAttribute(colors, 3));
    geo.computeVertexNormals();
    return geo;
  }, [s, depth]);
  useEffect(() => () => geometry.dispose(), [geometry]);
  return (
    <mesh geometry={geometry}>
      <meshBasicMaterial vertexColors side={DoubleSide} />
    </mesh>
  );
}
function ObstructionMap({
  s,
  placing,
  onPlace,
}: {
  s: Scenario;
  placing: boolean;
  onPlace: (p: Point) => void;
}) {
  const geometry = useMemo(() => {
    const positions: number[] = [],
      colors: number[] = [],
      indices: number[] = [],
      nx = 81,
      nz = 55;
    for (let j = 0; j < nz; j++)
      for (let i = 0; i < nx; i++) {
        const east = (i / (nx - 1)) * 2400,
          north = (j / (nz - 1)) * 1600;
        positions.push(east, -horizonDepth(s, 0, east, north), north);
        const color = new Color(
          obstructionAt(s, east, north) > 0 ? "#e84636" : "#358878",
        );
        colors.push(color.r, color.g, color.b);
      }
    for (let j = 0; j < nz - 1; j++)
      for (let i = 0; i < nx - 1; i++) {
        const a = j * nx + i,
          b = a + 1,
          c = a + nx + 1,
          d = a + nx;
        indices.push(a, c, b, a, d, c);
      }
    const geo = new BufferGeometry();
    geo.setAttribute("position", new Float32BufferAttribute(positions, 3));
    geo.setAttribute("color", new Float32BufferAttribute(colors, 3));
    geo.setIndex(indices);
    return geo;
  }, [s]);
  useEffect(() => () => geometry.dispose(), [geometry]);
  return (
    <mesh
      geometry={geometry}
      onClick={
        placing
          ? (e) => {
              e.stopPropagation();
              onPlace(
                surfacePoint(
                  s,
                  Math.max(0, Math.min(2400, Math.round(e.point.x))),
                  Math.max(0, Math.min(1600, Math.round(e.point.z))),
                ),
              );
            }
          : undefined
      }
    >
      <meshBasicMaterial vertexColors side={DoubleSide} />
    </mesh>
  );
}
export default function Geology({
  s,
  layers,
  heat,
  scan,
  cutaway,
  depth,
  placing,
  onPlace,
}: {
  s: Scenario;
  layers: boolean;
  heat: boolean;
  scan: boolean;
  cutaway: boolean;
  depth: number;
  placing: boolean;
  onPlace: (p: Point) => void;
}) {
  if (!s.terrain)
    return (
      <group>
        {layers &&
          s.layers.map((l, i) => (
            <mesh
              key={l.id}
              position={[1200, -(l.minDepth + l.maxDepth) / 2, 800]}
            >
              <boxGeometry args={[2400, l.maxDepth - l.minDepth, 1600]} />
              <meshBasicMaterial
                color={["#ad8556", "#8f7667", "#536777"][i]}
                transparent
                opacity={0.12}
                depthWrite={false}
              />
            </mesh>
          ))}
        {[
          { ...s.hardRock, color: "#a56349" },
          { ...s.reservoir, color: "#43b7a2" },
        ].map((b, i) => (
          <mesh
            key={i}
            position={[
              (b.east[0] + b.east[1]) / 2,
              -(b.depth[0] + b.depth[1]) / 2,
              (b.north[0] + b.north[1]) / 2,
            ]}
          >
            <boxGeometry
              args={[
                b.east[1] - b.east[0],
                b.depth[1] - b.depth[0],
                b.north[1] - b.north[0],
              ]}
            />
            <meshBasicMaterial color={b.color} transparent opacity={0.5} />
          </mesh>
        ))}
        <mesh
          rotation={[-Math.PI / 2, 0, 0]}
          position={[1200, 0, 800]}
          onClick={(e) => {
            if (placing) {
              e.stopPropagation();
              onPlace({
                east: Math.round(e.point.x),
                north: Math.round(e.point.z),
                depth: 0,
              });
            }
          }}
        >
          <planeGeometry args={[2400, 1600]} />
          <meshBasicMaterial
            color="#97825f"
            transparent
            opacity={0.3}
            side={DoubleSide}
          />
        </mesh>
      </group>
    );
  if (heat) return <ObstructionMap s={s} placing={placing} onPlace={onPlace} />;
  if (scan)
    return (
      <group>
        <Ground
          s={s}
          cutaway={false}
          placing={placing}
          onPlace={onPlace}
          invisible
        />
        <HeatSlice s={s} depth={depth} />
      </group>
    );
  return (
    <group>
      {layers &&
        [0, 1, 2].map((i) => (
          <Formation key={i} s={s} layer={i} cutaway={cutaway && !placing} />
        ))}
      <Ground
        s={s}
        cutaway={cutaway && !placing}
        placing={placing}
        onPlace={onPlace}
        invisible={!layers && !placing}
      />
      {layers &&
        [0, 1, 2].map((i) => (
          <Html
            key={i}
            position={[
              2400,
              -(
                horizonDepth(s, i, 2400, 700) +
                horizonDepth(s, i + 1, 2400, 700)
              ) / 2,
              700,
            ]}
          >
            <span className="scene-label">{materialNames[s.layers[i].id]}</span>
          </Html>
        ))}
      {s.terrain.hardBodies.map((body) => (
        <Body key={body.id} body={body} heat={heat} />
      ))}
      <Body body={s.terrain.reservoirBody} reservoir heat={heat} />
      <Html
        position={[
          s.terrain.reservoirBody.center.east,
          -s.terrain.reservoirBody.center.depth - 200,
          s.terrain.reservoirBody.center.north,
        ]}
        center
      >
        <span className="scene-label reservoir">Reservoir</span>
      </Html>
    </group>
  );
}
