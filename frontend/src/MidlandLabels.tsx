import { Html } from "@react-three/drei";
import { type Scenario } from "./types";
import { offset, surfaceDepth } from "./MidlandGeology";
const shortNames = [
  "Overburden",
  "Clear Fork",
  "U. Spraberry",
  "M. Spraberry",
  "L. Spraberry",
  "M. Leonard",
  "Dean",
  "Wolfcamp A",
  "Wolfcamp B",
  "Wolfcamp C",
  "Wolfcamp D",
];
function Label({
  name,
  position,
  oil = false,
}: {
  name: string;
  position: [number, number, number];
  oil?: boolean;
}) {
  return (
    <Html
      position={position}
      center
      zIndexRange={[100, 0]}
      style={{ pointerEvents: "none" }}
    >
      <div className="mid-label-anchor">
        <span
          className={"mid-layer-label" + (oil ? " oil" : "")}
          data-scene-label={name}
        >
          {name}
        </span>
      </div>
    </Html>
  );
}
export default function MidlandLabels({
  s,
  layers,
  slice,
}: {
  s: Scenario;
  layers: boolean;
  slice: number;
}) {
  const width = s.bounds.east[1] - s.bounds.east[0];
  const surfaceEast = s.bounds.east[0] + width * 0.3,
    surfaceNorth = 1000;
  return (
    <group name="formation-labels">
      <Label
        name="Surface"
        position={[
          surfaceEast,
          -surfaceDepth(s, surfaceEast, surfaceNorth) - 1,
          surfaceNorth,
        ]}
      />
      {layers &&
        s.layers.map((l, i) => {
          if (l.maxDepth < slice * 0.3048) return null;
          // Each anchor lies on the layer's actual side face. Stagger along that
          // face to keep labels on thin intervals readable, without screen rails.
          const east = s.bounds.east[1],
            north =
              s.bounds.north[0] +
              (s.bounds.north[1] - s.bounds.north[0]) * (0.3 + 0.2 * (i % 4));
          const depth =
            (Math.max(l.minDepth, slice * 0.3048) + l.maxDepth) / 2 +
            offset(s, east, north);
          return (
            <Label
              key={l.id}
              name={shortNames[i]}
              position={[east, -depth, north]}
            />
          );
        })}
      {s.oilPatches.map((body, i) => (
        <Label
          key={body.id}
          name={`Oil ${i + 1}`}
          oil
          position={[
            body.center.east,
            -body.center.depth - offset(s, body.center.east, body.center.north),
            body.center.north,
          ]}
        />
      ))}
      {s.costlyBeds.map((body, i) => (
        <Label
          key={body.id}
          name={`Bed ${i + 1}`}
          position={[
            body.center.east,
            -body.center.depth - offset(s, body.center.east, body.center.north),
            body.center.north,
          ]}
        />
      ))}
    </group>
  );
}
