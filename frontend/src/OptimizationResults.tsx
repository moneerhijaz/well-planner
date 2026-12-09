import { colors, fmt, labels, type Plan, type Route } from "./types";
const ft = (n: number) => fmt(n / 0.3048, 1);
export default function OptimizationResults({
  plan,
  selected,
  onSelect,
}: {
  plan: Plan;
  selected: string;
  onSelect: (id: string) => void;
}) {
  const report = plan.optimization;
  if (!report) return null;
  const rows = (["simple", "lowestCost", "maxContact"] as const).map(
    (category) => ({
      category,
      route: plan.alternatives.find((r) => r.id === plan.winners[category]),
    }),
  );
  const metrics: [string, (r: Route) => string][] = [
    ["Total modeled cost CU", (r) => fmt(r.metrics.costCU, 2)],
    [
      "Material cost CU",
      (r) => fmt(r.metrics.materialCostCU ?? r.metrics.costCU, 2),
    ],
    ["Steering penalty CU", (r) => fmt(r.metrics.steeringPenaltyCU ?? 0, 2)],
    [
      "CU/total contact ft",
      (r) => fmt(r.metrics.costCU / (r.metrics.reservoirContactM / 0.3048), 3),
    ],
    ["Measured depth ft", (r) => ft(r.metrics.mdM)],
    ["TVD ft", (r) => ft(r.metrics.tvdM)],
    ["Approach ft", (r) => ft(r.metrics.approachLengthM ?? 0)],
    ["Lateral ft", (r) => ft(r.metrics.lateralLengthM ?? 0)],
    [
      "Total wellbore reservoir contact ft",
      (r) => ft(r.metrics.reservoirContactM),
    ],
    ["Productive lateral contact ft", (r) => ft(r.metrics.lateralInZoneM ?? 0)],
    [
      "Approach / landing contact ft",
      (r) =>
        ft(
          Math.max(
            0,
            r.metrics.reservoirContactM - (r.metrics.lateralInZoneM ?? 0),
          ),
        ),
    ],
    [
      "Total contact / maximum %",
      (r) => fmt(r.metrics.contactOfMaximumPercent ?? 0, 2),
    ],
    [
      "Lateral inside oil %",
      (r) => fmt(r.metrics.lateralInZonePercent ?? 0, 2),
    ],
    [
      "Max DLS °/100 ft",
      (r) => fmt((r.metrics.maxDlsDegPer30M * 30.48) / 30, 3),
    ],
    [
      "Cumulative curvature °",
      (r) => fmt(r.metrics.cumulativeCurvatureDeg ?? 0, 2),
    ],
    ["Costly bed ft", (r) => ft(r.metrics.hardRockM)],
    ["Runtime to candidate s", (r) => fmt(r.metrics.runtimeS ?? 0, 2)],
    [
      "Lateral termination",
      (r) => r.parameters.lateralStopReason?.replaceAll("_", " ") ?? "",
    ],
  ];
  const data = report.pareto;
  const maxX = Math.max(1, ...data.map((p) => p.contactM));
  const maxY = Math.max(1, ...data.map((p) => p.costCU));
  const x = (v: number) => 60 + (v / maxX) * 600,
    y = (v: number) => 270 - (v / maxY) * 230;
  const front = data
    .filter((p) => p.frontier)
    .sort((a, b) => a.contactM - b.contactM);
  return (
    <section
      className="optimization-results"
      aria-label="Trajectory comparison"
    >
      <p>
        Best feasible solutions found within the configured budget. Maximum
        discovered total wellbore contact:{" "}
        <strong>{ft(report.maxContactM)} ft</strong>; lowest-cost eligibility:{" "}
        <strong>
          {fmt(report.settings.contactFraction * 100, 1)}% ·{" "}
          {ft(report.requiredContactM)} ft
        </strong>
        . Contact tie tolerance: {ft(report.settings.contactToleranceM)} ft.{" "}
        {fmt(report.runtimeS, 2)} s total runtime.
      </p>
      <p>
        {report.searchAlgorithm === "hybrid_astar_3d" ? (
          <>
            3D Hybrid A* · {report.goalPoses} entry guides ·{" "}
            {report.discoveredLandings} additional landings ·{" "}
            {fmt(report.generatedMotions)} drilling motions ·{" "}
            {fmt(report.terminalConnections)} terminal connections ·{" "}
          </>
        ) : (
          <>Traditional profiles · </>
        )}
        {plan.diagnostics.feasibleCount}/{plan.diagnostics.candidateCount}{" "}
        validated trajectories · {fmt(report.expandedNodes)} expanded states.{" "}
        {report.budgetExhausted
          ? "Search budget reached."
          : "Configured search completed."}
      </p>
      {report.unavailable.autonomous && <p>{report.unavailable.autonomous}</p>}
      <details>
        <summary>Search diagnostics</summary>
        <p>
          Rejected continuous trajectories:{" "}
          {Object.entries(plan.diagnostics.rejectedByReason)
            .map(
              ([reason, count]) => `${reason.replaceAll("_", " ")}: ${count}`,
            )
            .join("; ") || "none"}
          .
        </p>
        <p>
          Search interruptions:{" "}
          {Object.entries(report.referenceRejections)
            .map(
              ([reason, count]) => `${reason.replaceAll("_", " ")}: ${count}`,
            )
            .join("; ") || "none"}
          .
        </p>
        {report.searchAlgorithm === "hybrid_astar_3d" && (
          <p>
            Rejected drilling motions and connections:{" "}
            {Object.entries(report.rejectedMotions)
              .map(
                ([reason, count]) => `${reason.replaceAll("_", " ")}: ${count}`,
              )
              .join("; ") || "none"}
            . These are search expansions, separate from completed trajectory
            evaluations.
          </p>
        )}
        <p>
          Limits: {report.settings.maxEvaluations} trajectory evaluations,{" "}
          {fmt(report.settings.maxSearchNodes)} states in the shared 3D search,{" "}
          {report.settings.maxRuntimeS} seconds of search. Final selected-route
          validation and reporting are included in total runtime.
        </p>
      </details>
      <p>
        Objectives use total wellbore reservoir contact: productive lateral
        contact plus contact in the approach and landing. Productive lateral
        contact counts only the lateral section inside oil. Every alternative
        extends its lateral to a boundary or configured limit.
      </p>
      <div className="mid-table">
        <table>
          <thead>
            <tr>
              <th>Alternative / select</th>
              <th>Method</th>
              {metrics.map(([label]) => (
                <th key={label}>{label}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {rows.map(({ category, route }) => (
              <tr key={category} aria-selected={route?.id === selected}>
                <td>
                  <button
                    style={{ color: colors[category] }}
                    disabled={!route}
                    onClick={() => route && onSelect(route.id)}
                  >
                    {labels[category]}
                  </button>
                </td>
                {route ? (
                  <>
                    <td>{route.parameters.method}</td>
                    {metrics.map(([label, render]) => (
                      <td key={label}>{render(route)}</td>
                    ))}
                  </>
                ) : (
                  <td colSpan={metrics.length + 1}>
                    {report.unavailable[category]}
                  </td>
                )}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p>
        Shared winners use the same route and cost; routes are not forced apart.
        Contact is integrated over actual oil-volume intersections, with
        overlapping oil bodies counted once.
      </p>
      <figure className="pareto-chart">
        <figcaption>
          Cost–contact Pareto frontier · all validated candidates
        </figcaption>
        <svg
          viewBox="0 0 720 320"
          role="img"
          aria-label="Cost versus reservoir contact Pareto frontier"
        >
          <path d="M60 20V270H680" fill="none" stroke="#8095a5" />
          <text x="320" y="310" fill="currentColor">
            Total wellbore reservoir contact ft
          </text>
          <text x="5" y="16" fill="currentColor">
            Cost CU
          </text>
          <text x="60" y="288" fill="currentColor">
            0
          </text>
          <text x="610" y="288" fill="currentColor">
            {ft(maxX)}
          </text>
          <text x="5" y="40" fill="currentColor">
            {fmt(maxY)}
          </text>
          <polyline
            fill="none"
            stroke="#68dfb2"
            points={front
              .map((p) => `${x(p.contactM)},${y(p.costCU)}`)
              .join(" ")}
          />
          {data.map((p) => (
            <circle
              key={p.id}
              cx={x(p.contactM)}
              cy={y(p.costCU)}
              r={p.frontier ? 4 : 2.5}
              fill={p.frontier ? "#68dfb2" : "#8fa1b7"}
            >
              <title>
                {p.id}: {fmt(p.costCU, 2)} CU, {ft(p.contactM)} ft contact ·{" "}
                {p.method}
                {p.frontier ? " · non-dominated" : ""}
              </title>
            </circle>
          ))}
        </svg>
      </figure>
    </section>
  );
}
