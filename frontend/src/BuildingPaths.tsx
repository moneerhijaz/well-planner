import { useEffect, useLayoutEffect, useMemo, useRef } from "react";
import { useFrame, useThree } from "@react-three/fiber";
import { Line } from "@react-three/drei";
import {
  BufferGeometry,
  Float32BufferAttribute,
  LessDepth,
  Color,
  CurvePath,
  LineCurve3,
  TubeGeometry,
  Vector3,
  type Mesh,
} from "three";
import type { Line2 } from "three-stdlib";
import type { PlanProgress } from "./api";
import { colors, type Point } from "./types";
export type PreviewVisibility = {
  simple: boolean;
  lowestCost: boolean;
  maxContact: boolean;
  reference: boolean;
  smoothed: boolean;
  rejected: boolean;
  corridor: boolean;
};

function GrowingPath({
  points,
  color,
  width,
}: {
  points: Point[];
  color: string;
  width: number;
}) {
  const line = useRef<Line2>(null);
  const elapsed = useRef(0);
  const invalidate = useThree((state) => state.invalidate);
  const coordinates = useMemo(
    () =>
      points.map(
        (p) => [p.east, -p.depth, p.north] as [number, number, number],
      ),
    [points],
  );
  useLayoutEffect(() => {
    if (line.current)
      line.current.geometry.instanceCount = Math.max(
        1,
        Math.ceil((points.length - 1) * Math.min(1, elapsed.current / 0.45)),
      );
    invalidate();
  }, [coordinates, points.length, invalidate]);
  useFrame((_, delta) => {
    if (!line.current || elapsed.current >= 0.45) return;
    elapsed.current += Math.min(delta, 0.05);
    line.current.geometry.instanceCount = Math.max(
      1,
      Math.ceil((points.length - 1) * Math.min(1, elapsed.current / 0.45)),
    );
    invalidate();
  });
  if (points.length < 2) return null;
  return (
    <Line
      ref={line}
      points={coordinates}
      color={color}
      lineWidth={width}
      depthTest
      depthWrite
    />
  );
}

function CandidateHistory({
  candidates,
}: {
  candidates: PlanProgress["candidates"];
}) {
  const drawn = useRef(0);
  const tip = useRef<Mesh>(null);
  const invalidate = useThree((state) => state.invalidate);
  const geometry = useMemo(() => {
    const positions: number[] = [],
      vertexColors: number[] = [];
    for (const candidate of candidates) {
      const color = new Color(
        candidate.kind === "reference"
          ? "#bd9aff"
          : candidate.kind === "rejected"
            ? "#ff6464"
            : "#a7bfcc",
      );
      for (let i = 1; i < candidate.points.length; i++) {
        const a = candidate.points[i - 1],
          b = candidate.points[i];
        positions.push(a.east, -a.depth, a.north, b.east, -b.depth, b.north);
        vertexColors.push(color.r, color.g, color.b, color.r, color.g, color.b);
      }
    }
    const g = new BufferGeometry();
    g.setAttribute("position", new Float32BufferAttribute(positions, 3));
    g.setAttribute("color", new Float32BufferAttribute(vertexColors, 3));
    g.setDrawRange(0, 0);
    return g;
  }, [candidates]);
  useEffect(() => {
    invalidate();
    return () => geometry.dispose();
  }, [geometry, invalidate]);
  useFrame((_, delta) => {
    const count = geometry.attributes.position.count;
    const behind = count - drawn.current;
    // Catch up smoothly to batches without dropping candidate paths or blocking React.
    drawn.current = Math.min(
      count,
      drawn.current + Math.max(500, behind * 6) * Math.min(delta, 0.05),
    );
    const visible = Math.floor(drawn.current / 2) * 2;
    geometry.setDrawRange(0, visible);
    if (tip.current) {
      tip.current.visible = behind > 2 && visible > 0;
      if (visible > 0)
        tip.current.position.fromBufferAttribute(
          geometry.attributes.position,
          visible - 1,
        );
    }
    if (behind > 0) invalidate();
  });
  return (
    <group>
      <lineSegments
        name="tested-candidate-paths"
        geometry={geometry}
        userData={{ candidateCount: candidates.length }}
      >
        <lineBasicMaterial
          vertexColors
          transparent
          opacity={0.16}
          depthFunc={LessDepth}
          depthTest
          depthWrite={false}
          toneMapped={false}
        />
      </lineSegments>
      <mesh ref={tip} visible={false}>
        <sphereGeometry args={[12, 8, 8]} />
        <meshBasicMaterial color="#e5f3ff" depthTest depthWrite={false} />
      </mesh>
    </group>
  );
}
function Corridor({ path }: { path: PlanProgress["candidates"][number] }) {
  const geometry = useMemo(() => {
    const curve = new CurvePath<Vector3>();
    for (let i = 1; i < path.points.length; i++) {
      const a = path.points[i - 1],
        b = path.points[i];
      curve.add(
        new LineCurve3(
          new Vector3(a.east, -a.depth, a.north),
          new Vector3(b.east, -b.depth, b.north),
        ),
      );
    }
    return new TubeGeometry(
      curve,
      Math.max(12, path.points.length * 3),
      path.corridorM,
      8,
      false,
    );
  }, [path]);
  useEffect(() => () => geometry.dispose(), [geometry]);
  return (
    <mesh geometry={geometry} name="deviation-corridor">
      <meshBasicMaterial
        color="#bd9aff"
        wireframe
        transparent
        opacity={0.12}
        depthTest
        depthWrite={false}
      />
    </mesh>
  );
}
export default function BuildingPaths({
  progress,
  visibility,
}: {
  progress: PlanProgress;
  visibility: PreviewVisibility;
}) {
  const shown = useMemo(
    () => progress.candidates.filter((p) => visibility[p.kind]),
    [progress.candidates, visibility],
  );
  const corridors = useMemo(() => {
    const seen = new Set<string>();
    return progress.candidates.filter((p) => {
      if (p.kind !== "reference" || p.points.length < 2 || !p.corridorM)
        return false;
      const key = JSON.stringify([p.points, p.corridorM]);
      if (seen.has(key)) return false;
      seen.add(key);
      return true;
    });
  }, [progress.candidates]);
  return (
    <group name="building-paths">
      <CandidateHistory candidates={shown} />
      {visibility.corridor &&
        corridors.map((path) => <Corridor key={path.id} path={path} />)}
      {visibility.smoothed &&
        progress.paths
          .filter((path) => visibility[path.category])
          .map((path) => (
            <GrowingPath
              key={path.category}
              points={path.points}
              width={{ simple: 7, lowestCost: 5, maxContact: 2 }[path.category]}
              color={colors[path.category]}
            />
          ))}
    </group>
  );
}
