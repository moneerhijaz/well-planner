import { useEffect, useRef } from "react";
import { useThree, type ThreeEvent } from "@react-three/fiber";
import { Raycaster, Vector2 } from "three";
import { Rig } from "./WorldScene";
import { surfaceDepth } from "./MidlandGeology";
import type { Point, Scenario } from "./types";

export default function DraggableRig({
  s,
  rig,
  onMove,
  onDragging,
}: {
  s: Scenario;
  rig: Point;
  onMove: (point: Point) => void;
  onDragging: (active: boolean) => void;
}) {
  const { gl, camera, scene, controls } = useThree();
  const current = useRef({ s, rig, onMove, onDragging });
  current.current = { s, rig, onMove, onDragging };
  const drag = useRef<{ id: number; east: number; north: number }>();
  const raycaster = useRef(new Raycaster());
  const groundPoint = (x: number, y: number) => {
    const rect = gl.domElement.getBoundingClientRect();
    raycaster.current.setFromCamera(
      new Vector2(
        ((x - rect.left) / rect.width) * 2 - 1,
        (-(y - rect.top) / rect.height) * 2 + 1,
      ),
      camera,
    );
    const ground = scene.getObjectByName("midland-ground");
    return ground && raycaster.current.intersectObject(ground, false)[0]?.point;
  };
  useEffect(() => {
    const orbit = controls as unknown as { enabled: boolean } | null;
    const move = (e: PointerEvent) => {
      const active = drag.current;
      if (!active || e.pointerId !== active.id) return;
      const hit = groundPoint(e.clientX, e.clientY);
      if (!hit) return;
      const { s, onMove } = current.current;
      const east = Math.max(
        s.bounds.east[0],
        Math.min(s.bounds.east[1], hit.x + active.east),
      );
      const north = Math.max(
        s.bounds.north[0],
        Math.min(s.bounds.north[1], hit.z + active.north),
      );
      onMove({ east, north, depth: surfaceDepth(s, east, north) });
    };
    const end = (e?: PointerEvent) => {
      if (!drag.current || (e && e.pointerId !== drag.current.id)) return;
      drag.current = undefined;
      if (orbit) orbit.enabled = true;
      gl.domElement.style.cursor = "auto";
      current.current.onDragging(false);
    };
    const blur = () => end();
    window.addEventListener("pointermove", move);
    window.addEventListener("pointerup", end);
    window.addEventListener("pointercancel", end);
    window.addEventListener("blur", blur);
    return () => {
      window.removeEventListener("blur", blur);
      window.removeEventListener("pointermove", move);
      window.removeEventListener("pointerup", end);
      window.removeEventListener("pointercancel", end);
      end();
    };
  }, [gl, camera, scene, controls]);
  const start = (e: ThreeEvent<PointerEvent>) => {
    if (e.button !== 0) return;
    e.stopPropagation();
    const hit = groundPoint(e.clientX, e.clientY);
    if (!hit) return;
    drag.current = {
      id: e.pointerId,
      east: rig.east - hit.x,
      north: rig.north - hit.z,
    };
    if (controls) (controls as unknown as { enabled: boolean }).enabled = false;
    gl.domElement.style.cursor = "grabbing";
    onDragging(true);
  };
  return (
    <group
      name="draggable-rig"
      onPointerDown={start}
      onPointerOver={(e) => {
        e.stopPropagation();
        gl.domElement.style.cursor = drag.current ? "grabbing" : "grab";
      }}
      onPointerOut={() => {
        if (!drag.current) gl.domElement.style.cursor = "auto";
      }}
    >
      <Rig rig={rig} label="Rig" />
      <mesh
        name="rig-drag-handle"
        position={[rig.east, -rig.depth + 120, rig.north]}
      >
        <boxGeometry args={[145, 260, 125]} />
        <meshBasicMaterial colorWrite={false} depthWrite={false} />
      </mesh>
    </group>
  );
}
