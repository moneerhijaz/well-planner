import { useEffect, useMemo } from "react";
import {
  BufferGeometry,
  Color,
  DoubleSide,
  Float32BufferAttribute,
} from "three";
import { type Scenario, type Point } from "./types";

export function offset(s: Scenario, e: number, n: number) {
  const t = s.structure!;
  return (
    t.northGradient * n +
    (t.eastGradient ?? 0) * e +
    t.amplitudeM *
      Math.sin((2 * Math.PI * e) / t.wavelengthM + (t.phase ?? 0)) +
    (t.northAmplitudeM ?? 0) *
      Math.sin((2 * Math.PI * n) / (t.northWavelengthM ?? 1))
  );
}
export function surfaceDepth(s: Scenario, e: number, n: number) {
  const t = s.surface;
  if (!t) return 0;
  // Same grid and triangle split used to construct the visible surface.
  const x = Math.max(
    0,
    Math.min(
      t.columns - 1,
      ((e - s.bounds.east[0]) / (s.bounds.east[1] - s.bounds.east[0])) *
        (t.columns - 1),
    ),
  );
  const y = Math.max(
    0,
    Math.min(
      t.rows - 1,
      ((n - s.bounds.north[0]) / (s.bounds.north[1] - s.bounds.north[0])) *
        (t.rows - 1),
    ),
  );
  const i = Math.min(t.columns - 2, Math.floor(x)),
    j = Math.min(t.rows - 2, Math.floor(y)),
    u = x - i,
    v = y - j;
  const a = t.depths[j * t.columns + i],
    b = t.depths[j * t.columns + i + 1],
    c = t.depths[(j + 1) * t.columns + i + 1],
    d = t.depths[(j + 1) * t.columns + i];
  return u >= v ? a + (b - a) * u + (c - b) * v : a + (c - d) * u + (d - a) * v;
}
function shell(
  s: Scenario,
  top: number,
  base: number,
  east: [number, number],
  north: [number, number],
  color: string,
  ground = false,
  interiorOpacity = 0.22,
) {
  const nx = 48,
    nz = 96,
    positions: number[] = [],
    colors: number[] = [],
    indices: number[] = [];
  const bottom = s.layers[s.layers.length - 1].maxDepth;
  const alphaAt = (e: number, depth: number, n: number) => {
    const distance = Math.max(
      0,
      Math.min(depth - surfaceDepth(s, e, n), bottom + offset(s, e, n) - depth),
    );
    // Solid outer 30 m, then a smooth 150 m fade into the interior.
    const t = Math.max(0, Math.min(1, (distance - 30) / 150));
    return 1 - (1 - interiorOpacity) * t * t * (3 - 2 * t);
  };
  const seed = s.surface?.seed ?? 0,
    phase = seed * 0.618 + 2.1;
  for (let face = 0; face < (ground ? 1 : 2); face++)
    for (let j = 0; j <= nz; j++)
      for (let i = 0; i <= nx; i++) {
        const e = east[0] + ((east[1] - east[0]) * i) / nx,
          n = north[0] + ((north[1] - north[0]) * j) / nz;
        const d = face === 0 ? top : base;
        const depth =
          ground || d === 0 ? surfaceDepth(s, e, n) : d + offset(s, e, n);
        positions.push(e, -depth, n);
        let c: Color;
        const grain =
          Math.sin(e * 1.91 + n * 2.17 + phase) *
          Math.cos(n * 1.37 - e * 0.71) *
          0.09;
        if (ground) {
          const patch =
            Math.sin(e / 155 + phase) * Math.cos(n / 270 - phase) +
            0.38 * Math.sin(e / 60 + n / 100);
          const drainage = Math.abs(Math.sin(n / 560 + phase) * 150 - e + 130);
          const road = Math.abs(e + 90 + 30 * Math.sin(n / 500)) < 19 && n > 50;
          c = new Color(
            road
              ? "#bba379"
              : drainage < 90 || patch > 0.35
                ? "#7f8750"
                : patch < -0.2
                  ? "#c5aa78"
                  : "#997952",
          );
          c.multiplyScalar(1 + grain);
        } else {
          const bedding =
            0.1 * Math.sin(depth * 1.4 + e * 0.018 + n * 0.008) +
            0.05 * Math.sin(depth * 5.2);
          c = new Color(color).multiplyScalar(1 + bedding + grain * 0.5);
        }
        colors.push(c.r, c.g, c.b, ground ? 1 : alphaAt(e, depth, n));
      }
  const count = (nx + 1) * (nz + 1);
  for (let j = 0; j < nz; j++)
    for (let i = 0; i < nx; i++) {
      const a = j * (nx + 1) + i,
        b = a + 1,
        c = a + nx + 2,
        d = a + nx + 1;
      // The terrain owns the outer top; each formation owns its upper boundary.
      // Avoid overlapping coplanar faces, which flicker at grazing angles.
      if (ground || top !== 0) indices.push(a, c, b, a, d, c);
      if (!ground && base === bottom)
        indices.push(
          a + count,
          b + count,
          c + count,
          a + count,
          c + count,
          d + count,
        );
    }
  if (!ground) {
    const edge: number[] = [];
    for (let i = 0; i <= nx; i++) edge.push(i);
    for (let j = 1; j <= nz; j++) edge.push(j * (nx + 1) + nx);
    for (let i = nx - 1; i >= 0; i--) edge.push(nz * (nx + 1) + i);
    for (let j = nz - 1; j > 0; j--) edge.push(j * (nx + 1));
    const start = positions.length / 3;
    const steps = Math.max(2, Math.ceil((base - top) / 20));
    for (let row = 0; row <= steps; row++) {
      const t = row / steps;
      for (const a of edge) {
        const b = a + count;
        const e = positions[a * 3],
          n = positions[a * 3 + 2];
        const y = positions[a * 3 + 1] * (1 - t) + positions[b * 3 + 1] * t;
        positions.push(e, y, n);
        for (let channel = 0; channel < 3; channel++)
          colors.push(
            colors[a * 4 + channel] * (1 - t) + colors[b * 4 + channel] * t,
          );
        colors.push(alphaAt(e, -y, n));
      }
    }
    for (let row = 0; row < steps; row++)
      for (let i = 0; i < edge.length; i++) {
        const a = start + row * edge.length + i;
        const b = start + row * edge.length + ((i + 1) % edge.length);
        indices.push(
          a,
          b,
          a + edge.length,
          b,
          b + edge.length,
          a + edge.length,
        );
      }
  }
  const geometry = new BufferGeometry();
  geometry.setAttribute("position", new Float32BufferAttribute(positions, 3));
  geometry.setAttribute("color", new Float32BufferAttribute(colors, 4));
  geometry.setIndex(indices);
  geometry.computeVertexNormals();
  return geometry;
}
export function Band({
  s,
  top,
  base,
  color,
  selected = false,
  east = s.bounds.east,
  north = s.bounds.north,
}: {
  s: Scenario;
  top: number;
  base: number;
  color: string;
  selected?: boolean;
  east?: [number, number];
  north?: [number, number];
}) {
  const geometry = useMemo(
    () =>
      shell(s, top, base, east, north, color, false, selected ? 0.42 : 0.22),
    [s, top, base, east, north, color, selected],
  );
  useEffect(() => () => geometry.dispose(), [geometry]);
  return (
    <mesh name="formation-band" geometry={geometry}>
      <meshBasicMaterial
        vertexColors
        alphaToCoverage
        opacity={1}
        depthWrite
        depthTest
        side={DoubleSide}
      />
    </mesh>
  );
}

export function Surface({
  s,
  onPlace,
  placing,
}: {
  s: Scenario;
  onPlace: (p: Point) => void;
  placing: boolean;
}) {
  const geometry = useMemo(
    () => shell(s, 0, 0, s.bounds.east, s.bounds.north, "#b2a179", true),
    [s],
  );
  useEffect(() => () => geometry.dispose(), [geometry]);
  return (
    <mesh
      name="midland-ground"
      geometry={geometry}
      onClick={(e) => {
        if (placing) {
          e.stopPropagation();
          onPlace({
            east: e.point.x,
            north: e.point.z,
            depth: surfaceDepth(s, e.point.x, e.point.z),
          });
        }
      }}
    >
      <meshStandardMaterial vertexColors roughness={1} side={DoubleSide} />
    </mesh>
  );
}

export function footprintRadius(
  body: import("./types").MidlandBody,
  angle: number,
) {
  const radius = (theta: number, angular: boolean) =>
    1 +
    body.amplitude *
      (0.7 * Math.sin(3 * theta + body.phase) +
        0.3 * Math.cos(5 * theta - body.phase) +
        (angular
          ? 0.45 * Math.sin(11 * theta + 2 * body.phase) +
            0.25 * Math.cos(17 * theta - body.phase)
          : 0));
  if (!body.outlineSegments) return radius(angle, false);
  const step = (2 * Math.PI) / body.outlineSegments;
  angle = ((angle % (2 * Math.PI)) + 2 * Math.PI) % (2 * Math.PI);
  const a = Math.floor(angle / step) * step,
    b = a + step;
  const r0 = radius(a, true),
    r1 = radius(b, true);
  return (
    (r0 * r1 * Math.sin(step)) /
    (r1 * Math.sin(b - angle) + r0 * Math.sin(angle - a))
  );
}
export function Feature({
  s,
  body,
  oil = false,
}: {
  s: Scenario;
  body: import("./types").MidlandBody;
  oil?: boolean;
}) {
  const geometry = useMemo(() => {
    const positions: number[] = [],
      indices: number[] = [];
    const a = (body.azimuthDeg * Math.PI) / 180;
    const add = (x: number, y: number, z: number) => {
      const east = body.center.east + Math.cos(a) * x - Math.sin(a) * y,
        north = body.center.north + Math.sin(a) * x + Math.cos(a) * y;
      positions.push(
        east,
        -body.center.depth - z - offset(s, east, north),
        north,
      );
    };
    if (oil) {
      const segments = body.outlineSegments || 96,
        rings = 16,
        count = (segments + 1) * (rings + 1);
      for (const sign of [-1, 1])
        for (let j = 0; j <= rings; j++)
          for (let i = 0; i <= segments; i++) {
            const theta = (i / segments) * Math.PI * 2,
              r = (j / rings) * footprintRadius(body, theta);
            add(
              Math.cos(theta) * r * body.radii.east,
              Math.sin(theta) * r * body.radii.north,
              sign * body.radii.depth,
            );
          }
      for (let face = 0; face < 2; face++)
        for (let j = 0; j < rings; j++)
          for (let i = 0; i < segments; i++) {
            const p = face * count + j * (segments + 1) + i,
              q = p + segments + 1;
            indices.push(p, p + 1, q + 1, p, q + 1, q);
          }
      for (let i = 0; i < segments; i++) {
        const p = rings * (segments + 1) + i;
        indices.push(p, p + 1, p + count + 1, p, p + count + 1, p + count);
      }
    } else {
      const nx = 64,
        nz = 32;
      for (let j = 0; j <= nz; j++)
        for (let i = 0; i <= nx; i++) {
          const theta = (j / nz) * Math.PI,
            phi = (i / nx) * Math.PI * 2,
            x = Math.sin(theta) * Math.cos(phi),
            y = Math.sin(theta) * Math.sin(phi),
            z = Math.cos(theta);
          const r =
            1 +
            body.amplitude *
              Math.sin(3 * x + body.phase) *
              Math.cos(4 * y - body.phase) *
              Math.sin(3 * z + 0.5);
          add(
            x * r * body.radii.east,
            y * r * body.radii.north,
            z * r * body.radii.depth,
          );
        }
      for (let j = 0; j < nz; j++)
        for (let i = 0; i < nx; i++) {
          const p = j * (nx + 1) + i,
            q = p + nx + 1;
          indices.push(p, p + 1, q + 1, p, q + 1, q);
        }
    }
    const g = new BufferGeometry();
    g.setAttribute("position", new Float32BufferAttribute(positions, 3));
    g.setIndex(indices);
    g.computeVertexNormals();
    return g;
  }, [s, body, oil]);
  useEffect(() => () => geometry.dispose(), [geometry]);
  return (
    <mesh name={body.id} geometry={geometry}>
      <meshStandardMaterial
        color={oil ? "#31dc93" : "#c25d45"}
        roughness={0.95}
        side={DoubleSide}
        depthWrite
        depthTest
      />
    </mesh>
  );
}
