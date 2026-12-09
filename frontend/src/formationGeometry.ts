import { BufferGeometry, Float32BufferAttribute, Color } from "three";
import { type Scenario } from "./types";
import { horizonDepth } from "./terrain";

// Closed, indexed shell: two complete horizon surfaces and all four walls.
// Shared edge vertices make every edge belong to exactly two triangles.
export function formationGeometry(s: Scenario, layer: number, cutaway = false) {
  const nx = s.terrain!.columns,
    nz = s.terrain!.rows,
    count = nx * nz;
  const maxNorth = cutaway ? 800 : 1600;
  const positions: number[] = [],
    colors: number[] = [],
    indices: number[] = [];
  for (let surface = 0; surface < 2; surface++)
    for (let j = 0; j < nz; j++)
      for (let i = 0; i < nx; i++) {
        const east = (i / (nx - 1)) * 2400,
          north = (j / (nz - 1)) * maxNorth;
        const depth = horizonDepth(s, layer + surface, east, north);
        positions.push(east, -depth, north);
        const grain =
          Math.sin(east * 0.23 + depth * 0.17) * Math.cos(north * 0.19) * 0.045;
        const band =
          layer === 0
            ? Math.sin(depth / 22 + east / 170) * 0.05
            : layer === 1
              ? Math.sin(depth / 12 + east / 240 + north / 180) * 0.12
              : Math.sin(east / 85 + depth / 65) * Math.cos(north / 75) * 0.13;
        const c = new Color(
          ["#ad8556", "#8f7667", "#536777"][layer],
        ).multiplyScalar(1 + band + grain);
        colors.push(c.r, c.g, c.b);
      }
  for (let j = 0; j < nz - 1; j++)
    for (let i = 0; i < nx - 1; i++) {
      const a = j * nx + i,
        b = a + 1,
        c = a + nx + 1,
        d = a + nx;
      indices.push(a, c, b, a, d, c);
      indices.push(
        a + count,
        b + count,
        c + count,
        a + count,
        c + count,
        d + count,
      );
    }
  const edge: number[] = [];
  for (let i = 0; i < nx; i++) edge.push(i);
  for (let j = 1; j < nz; j++) edge.push(j * nx + nx - 1);
  for (let i = nx - 2; i >= 0; i--) edge.push((nz - 1) * nx + i);
  for (let j = nz - 2; j > 0; j--) edge.push(j * nx);
  for (let i = 0; i < edge.length; i++) {
    const a = edge[i],
      b = edge[(i + 1) % edge.length];
    indices.push(a, b, a + count, b, b + count, a + count);
  }
  const g = new BufferGeometry();
  g.setAttribute("position", new Float32BufferAttribute(positions, 3));
  g.setAttribute("color", new Float32BufferAttribute(colors, 3));
  g.setIndex(indices);
  g.computeVertexNormals();
  return g;
}

export function groundGeometry(s: Scenario, cutaway = false) {
  const nx = s.terrain!.columns,
    nz = s.terrain!.rows,
    positions: number[] = [],
    colors: number[] = [],
    indices: number[] = [];
  const phase = (s.terrain!.seed % 1000) / 100;
  for (let j = 0; j < nz; j++)
    for (let i = 0; i < nx; i++) {
      const east = (i / (nx - 1)) * 2400,
        north = (j / (nz - 1)) * (cutaway ? 800 : 1600),
        depth = horizonDepth(s, 0, east, north);
      positions.push(east, -depth + 0.4, north);
      const slope =
        Math.hypot(
          horizonDepth(s, 0, Math.min(2400, east + 10), north) - depth,
          horizonDepth(s, 0, east, Math.min(1600, north + 10)) - depth,
        ) / 10;
      const moisture =
        Math.sin(east / 340 + phase) * Math.cos(north / 270 - phase) +
        0.3 * Math.sin((east + north) / 110);
      const grain =
        Math.sin(east * 1.3 + north * 0.7) * Math.cos(north * 1.9) * 0.08;
      const c = new Color(
        moisture < -0.45
          ? "#c8b47a"
          : slope > 0.35 || moisture < 0.05
            ? "#8e6947"
            : "#527337",
      ).multiplyScalar(1 + grain);
      colors.push(c.r, c.g, c.b);
    }
  for (let j = 0; j < nz - 1; j++)
    for (let i = 0; i < nx - 1; i++) {
      const a = j * nx + i,
        b = a + 1,
        c = a + nx + 1,
        d = a + nx;
      indices.push(a, c, b, a, d, c);
    }
  const g = new BufferGeometry();
  g.setAttribute("position", new Float32BufferAttribute(positions, 3));
  g.setAttribute("color", new Float32BufferAttribute(colors, 3));
  g.setIndex(indices);
  g.computeVertexNormals();
  return g;
}
