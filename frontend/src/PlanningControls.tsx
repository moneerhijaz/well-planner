import type { OptimizationSettings } from "./types";
export default function PlanningControls({
  value,
  onChange,
}: {
  value: OptimizationSettings;
  onChange: (value: OptimizationSettings) => void;
}) {
  const fields: [
    keyof OptimizationSettings,
    string,
    number,
    number,
    number,
    number,
  ][] = [
    ["maxDlsDegPer100Ft", "Maximum DLS °/100 ft", 1, 15, 0.5, 1],
    ["contactFraction", "Minimum contact % of maximum", 10, 100, 1, 100],
    ["maxLateralM", "Maximum lateral ft", 100, 20000, 100, 1 / 0.3048],
    ["resolutionM", "Maximum motion step ft", 164, 1312, 25, 1 / 0.3048],
    ["maxEvaluations", "Maximum trajectory evaluations", 8, 2000, 1, 1],
    ["maxSearchNodes", "3D search state budget", 200, 120000, 100, 1],
    ["maxRuntimeS", "Search time budget seconds", 2, 600, 1, 1],
    ["curvatureWeight", "Curvature penalty CU/rad", 0, 10000, 5, 1],
    ["tortuosityWeight", "Tortuosity penalty CU·m", 0, 1000000, 100, 1],
    ["directionChangeWeight", "Direction reversal penalty CU", 0, 10000, 5, 1],
  ];
  return (
    <div className="mid-controls planning-controls">
      <label>
        Planning method
        <select
          aria-label="Planning method"
          value={value.method}
          onChange={(e) =>
            onChange({
              ...value,
              method: e.target.value as OptimizationSettings["method"],
            })
          }
        >
          <option value="traditional">Traditional well planning</option>
          <option value="autonomous">Autonomous 3D path planning</option>
        </select>
      </label>
      <details>
        <summary>Planning constraints</summary>
        {fields.map(([key, label, min, max, step, scale]) => (
          <label key={key}>
            {label}
            <input
              type="number"
              aria-label={label}
              min={min}
              max={max}
              step={step}
              value={Number(((value[key] as number) * scale).toFixed(2))}
              onChange={(e) => {
                const v = e.target.valueAsNumber;
                if (Number.isFinite(v))
                  onChange({ ...value, [key]: v / scale });
              }}
            />
          </label>
        ))}
        <p className="hint">
          Minimum turning radius:{" "}
          {(
            30.48 /
            ((value.maxDlsDegPer100Ft * Math.PI) / 180) /
            0.3048
          ).toFixed(0)}{" "}
          ft. Cost includes the complete well. CU are modeled cost units, not
          dollars.
        </p>
      </details>
    </div>
  );
}
