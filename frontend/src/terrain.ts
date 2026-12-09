import { type Point, type Scenario, type RockBody } from "./types";
export function horizonDepth(
  s: Scenario,
  index: number,
  east: number,
  north: number,
) {
  const t = s.terrain;
  if (!t) return index === 0 ? 0 : s.layers[Math.min(index - 1, 2)].maxDepth;
  const nx = t.columns,
    nz = t.rows;
  const x = Math.max(0, Math.min(nx - 1, (east / 2400) * (nx - 1))),
    z = Math.max(0, Math.min(nz - 1, (north / 1600) * (nz - 1)));
  const ix = Math.min(nx - 2, Math.floor(x)),
    iz = Math.min(nz - 2, Math.floor(z)),
    u = x - ix,
    v = z - iz,
    d = t.horizons[index].depths;
  const a = d[iz * nx + ix],
    b = d[iz * nx + ix + 1],
    c = d[(iz + 1) * nx + ix + 1],
    e = d[(iz + 1) * nx + ix];
  return u >= v ? a + (b - a) * u + (c - b) * v : a + (c - e) * u + (e - a) * v;
}
export const surfacePoint = (
  s: Scenario,
  east: number,
  north: number,
): Point => ({ east, north, depth: horizonDepth(s, 0, east, north) });
export function radialScale(x: number, y: number, z: number, body: RockBody) {
  return (
    1 +
    body.amplitude *
      Math.sin(3 * x + body.phase) *
      Math.cos(4 * y - body.phase) *
      Math.sin(3 * z + 0.5)
  );
}
export function inBody(p: Point, body: RockBody) {
  const x = (p.east - body.center.east) / body.radii.east,
    y = (p.north - body.center.north) / body.radii.north,
    z = (p.depth - body.center.depth) / body.radii.depth;
  const length = Math.hypot(x, y, z);
  return (
    length < 1e-12 ||
    length <= radialScale(x / length, y / length, z / length, body)
  );
}
export function difficultyAt(s: Scenario, p: Point): number | null {
  if (
    p.depth < horizonDepth(s, 0, p.east, p.north) ||
    p.depth > horizonDepth(s, 3, p.east, p.north)
  )
    return null;
  if (s.terrain?.hardBodies.some((b) => inBody(p, b)))
    return s.hardRock.costRate;
  const i =
    p.depth < horizonDepth(s, 1, p.east, p.north)
      ? 0
      : p.depth < horizonDepth(s, 2, p.east, p.north)
        ? 1
        : 2;
  return s.layers[i].costRate;
}

// Vertical exposure above reservoir depth. Used only for the surface obstruction map.
export function obstructionAt(s: Scenario, east: number, north: number) {
  if (!s.terrain) return 0;
  const bodies = s.terrain.hardBodies.filter(
    (b) =>
      Math.abs(east - b.center.east) <= b.radii.east * (1 + b.amplitude) &&
      Math.abs(north - b.center.north) <= b.radii.north * (1 + b.amplitude),
  );
  if (!bodies.length) return 0;
  const top = Math.max(
    horizonDepth(s, 0, east, north),
    Math.min(
      ...bodies.map((b) => b.center.depth - b.radii.depth * (1 + b.amplitude)),
    ),
  );
  const bottom = Math.min(
    s.terrain.reservoirBody.center.depth,
    Math.max(
      ...bodies.map((b) => b.center.depth + b.radii.depth * (1 + b.amplitude)),
    ),
  );
  let exposure = 0;
  for (let d = top; d < bottom; d += 10) {
    const ds = Math.min(10, bottom - d);
    if (bodies.some((b) => inBody({ east, north, depth: d + ds / 2 }, b)))
      exposure += ds;
  }
  return exposure;
}
