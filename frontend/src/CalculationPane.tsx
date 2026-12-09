import { useEffect, useRef, useState } from "react";
import {
  type Plan,
  type Route,
  type Scenario,
  fmt,
  labels,
  materialNames,
  objectives,
} from "./types";

const checkNames: Record<string, string> = {
  parameter_constraints: "Build handles fit above landing",
  bounds: "Every point inside the terrain",
  monotone_depth: "Depth never decreases",
  endpoint_in_reservoir: "Endpoint lies inside reservoir",
  minimum_contact: "Minimum reservoir contact",
  demo_curvature: "Maximum dogleg severity",
};
export default function CalculationPane({
  plan,
  route,
  scenario,
  onClose,
}: {
  plan: Plan;
  route: Route;
  scenario: Scenario;
  onClose: () => void;
}) {
  const dialog = useRef<HTMLDialogElement>(null);
  const [tab, setTab] = useState<"calculations" | "decisions" | "rankings">(
      "calculations",
    ),
    [page, setPage] = useState(0),
    [kind, setKind] = useState<"integration" | "curvature">("integration"),
    [query, setQuery] = useState(""),
    [filter, setFilter] = useState("all"),
    [expanded, setExpanded] = useState(route.id);
  useEffect(() => {
    const el = dialog.current!,
      previous = document.activeElement as HTMLElement;
    el.showModal();
    return () => {
      el.close();
      previous?.focus();
    };
  }, []);
  const audit = route.calculations;
  const rows = kind === "integration" ? audit?.integration : audit?.curvature;
  const totalPages = Math.max(1, Math.ceil((rows?.length ?? 0) / 50));
  const candidates = (plan.audit?.candidates ?? []).filter(
    (c) =>
      c.id.includes(query) &&
      (filter === "all" ||
        (filter === "feasible"
          ? Object.keys(c.rank).length > 0
          : c.checks.some((k) => !k.passed))),
  );
  const objectiveOrder = objectives.map((o) => ({
    objective: o,
    ids: (plan.audit?.candidates ?? [])
      .filter((c) => c.rank[o])
      .sort((a, b) => a.rank[o] - b.rank[o]),
  }));
  return (
    <dialog ref={dialog} className="calculation-pane" onCancel={onClose}>
      <div className="audit-heading">
        <div>
          <h2>Calculations & decisions</h2>
          <code>{route.id}</code>
        </div>
        <button onClick={onClose} aria-label="Close calculations">
          Close ×
        </button>
      </div>
      <nav className="audit-tabs" aria-label="Calculation views">
        {(["calculations", "decisions", "rankings"] as const).map((t) => (
          <button key={t} aria-pressed={tab === t} onClick={() => setTab(t)}>
            {t === "calculations"
              ? "Path calculations"
              : t === "decisions"
                ? "Candidate decisions"
                : "Objective rankings"}
          </button>
        ))}
      </nav>
      <div className="audit-content">
        <p className="audit-context">
          Scenario seed {scenario.terrain?.seed} ·{" "}
          {plan.diagnostics.candidateCount} candidates ·{" "}
          {plan.diagnostics.feasibleCount} passed · 5 m integration step
        </p>
        {tab === "calculations" && (
          <>
            <h3>Geometry construction</h3>
            <p>
              Vertical segment → cubic Bézier build with perpendicular detour →
              straight lateral.
            </p>
            <pre>
              {
                "B(t) = (1−t)³P₀ + 3(1−t)²tP₁ + 3(1−t)t²P₂ + t³P₃\nC(t) = B(t) + b · sin²(πt) · perpendicular(heading)\nt = 0, 1/300, …, 1"
              }
            </pre>
            <div className="audit-values">
              <span>
                Kickoff depth <b>{fmt(route.parameters.kickoffDepth, 5)} m</b>
              </span>
              <span>
                Heading{" "}
                <b>{fmt(route.parameters.headingDeg ?? 0, 5)}° from north</b>
              </span>
              <span>
                Handle <b>{route.parameters.handle} m</b>
              </span>
              <span>
                Detour <b>{route.parameters.detourNorth} m</b>
              </span>
            </div>
            <div className="table-scroll">
              <table>
                <thead>
                  <tr>
                    <th>CONTROL POINT</th>
                    <th>EAST</th>
                    <th>NORTH</th>
                    <th>DEPTH</th>
                  </tr>
                </thead>
                <tbody>
                  {route.parameters.controlPoints?.map((p, i) => (
                    <tr key={i}>
                      <td>P{i}</td>
                      <td>{fmt(p.east, 6)}</td>
                      <td>{fmt(p.north, 6)}</td>
                      <td>{fmt(p.depth, 6)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <h3>Material cost calculation</h3>
            <pre>
              {
                "For each chord: n = ceil(chord length / 5)\nFor each subsegment: ds = chord length / n\nmaterial = classify(midpoint)\ncost = Σ(ds × material rate)\ncontact = Σ(ds where midpoint is inside the reservoir)"
              }
            </pre>
            <div className="table-scroll">
              <table>
                <thead>
                  <tr>
                    <th>MATERIAL</th>
                    <th>LENGTH × RATE</th>
                    <th>COST</th>
                  </tr>
                </thead>
                <tbody>
                  {Object.entries(route.materialLengthsM).map(
                    ([name, length]) => {
                      const rate =
                        name === "hardRock"
                          ? scenario.hardRock.costRate
                          : scenario.layers.find((l) => l.id === name)!
                              .costRate;
                      return (
                        <tr key={name}>
                          <td>{materialNames[name]}</td>
                          <td>
                            {fmt(length, 6)} m × {rate} CU/m
                          </td>
                          <td>{fmt(length * rate, 6)} CU</td>
                        </tr>
                      );
                    },
                  )}
                  <tr>
                    <td>Total</td>
                    <td>{fmt(route.metrics.lengthM, 6)} m</td>
                    <td>{fmt(route.metrics.costCU, 6)} CU</td>
                  </tr>
                </tbody>
              </table>
            </div>
            <h3>Curvature calculation</h3>
            <pre>
              {
                "u = station[i] − station[i−1]\nv = station[i+1] − station[i]\nθ = acos(clamp(dot(u,v) / (|u|·|v|), −1, 1))\nDLS = degrees(θ) × 30 / ((|u|+|v|)/2)\nmax DLS = maximum over all station triplets"
              }
            </pre>
            <p>
              Maximum:{" "}
              <strong>{fmt(route.metrics.maxDlsDegPer30M, 6)}°/30 m</strong> ·
              limit {scenario.planner.demoMaxDlsDegPer30M}°/30 m.
            </p>
            <h3>Individual calculations</h3>
            <div className="audit-pagination">
              <select
                aria-label="Calculation type"
                value={kind}
                onChange={(e) => {
                  setKind(e.target.value as typeof kind);
                  setPage(0);
                }}
              >
                <option value="integration">
                  Every cost and contact subsegment
                </option>
                <option value="curvature">
                  Every station curvature calculation
                </option>
              </select>
              <span>{rows?.length ?? 0} records</span>
            </div>
            <div className="table-scroll audit-records">
              <table>
                <thead>
                  <tr>
                    {(kind === "integration"
                      ? [
                          "#",
                          "MIDPOINT E / N / D",
                          "ds (m)",
                          "MATERIAL",
                          "RATE",
                          "ds × RATE",
                          "Σ COST",
                          "CONTACT",
                          "Σ CONTACT",
                        ]
                      : [
                          "STATION",
                          "MD",
                          "|u|",
                          "|v|",
                          "ANGLE (°)",
                          "DLS (°/30 m)",
                        ]
                    ).map((h) => (
                      <th key={h}>{h}</th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {kind === "integration"
                    ? audit?.integration
                        .slice(page * 50, page * 50 + 50)
                        .map((r) => (
                          <tr key={r.index}>
                            <td>{r.index}</td>
                            <td>
                              {[r.east, r.north, r.depth]
                                .map((x) => fmt(x, 3))
                                .join(" / ")}
                            </td>
                            <td>{fmt(r.ds, 6)}</td>
                            <td>{materialNames[r.material]}</td>
                            <td>{r.rate}</td>
                            <td>{fmt(r.cost, 6)}</td>
                            <td>{fmt(r.cumulativeCost, 6)}</td>
                            <td>{fmt(r.contact, 6)}</td>
                            <td>{fmt(r.cumulativeContact, 6)}</td>
                          </tr>
                        ))
                    : audit?.curvature
                        .slice(page * 50, page * 50 + 50)
                        .map((r) => (
                          <tr key={r.station}>
                            <td>{r.station}</td>
                            <td>{fmt(r.md, 4)}</td>
                            <td>{fmt(r.incomingLength, 6)}</td>
                            <td>{fmt(r.outgoingLength, 6)}</td>
                            <td>{fmt(r.angleDeg, 6)}</td>
                            <td>{fmt(r.dls, 6)}</td>
                          </tr>
                        ))}
                </tbody>
              </table>
            </div>
            <div className="audit-pagination">
              <button disabled={!page} onClick={() => setPage((p) => p - 1)}>
                Previous
              </button>
              <span>
                Page {page + 1} / {totalPages}
              </span>
              <button
                disabled={page + 1 >= totalPages}
                onClick={() => setPage((p) => p + 1)}
              >
                Next
              </button>
            </div>
            <p className="hint">
              Displayed values are rounded. Export plan includes every record at
              full precision.
            </p>
          </>
        )}
        {tab === "decisions" && (
          <>
            <h3>Search decision tree</h3>
            <p>
              Each candidate follows these checks in order. A failed check stops
              evaluation; later checks are marked not run.
            </p>
            <div className="decision-tree">
              {Object.entries(checkNames).map(([name, label]) => {
                const checks =
                  plan.audit?.candidates.flatMap((c) =>
                    c.checks.filter((k) => k.name === name),
                  ) ?? [];
                return (
                  <div className="tree-node" key={name}>
                    <strong>{label}</strong>
                    <div>
                      <span className="pass">
                        {checks.filter((c) => c.passed).length} pass ↓
                      </span>
                      <span className="fail">
                        {checks.filter((c) => !c.passed).length} reject → stop
                      </span>
                      <span>
                        {plan.diagnostics.candidateCount - checks.length} not
                        run
                      </span>
                    </div>
                  </div>
                );
              })}
              <div className="tree-node">
                <strong>
                  Rank {plan.diagnostics.feasibleCount} feasible candidates by
                  each objective
                </strong>
              </div>
            </div>
            <details>
              <summary>Evaluation rules</summary>
              <ol>{plan.audit?.rules.map((r) => <li key={r}>{r}</li>)}</ol>
            </details>
            <h3>Candidate-by-candidate trace</h3>
            <div className="audit-pagination">
              <input
                aria-label="Filter candidate IDs"
                placeholder="Filter candidate ID"
                value={query}
                onChange={(e) => setQuery(e.target.value)}
              />
              <select
                aria-label="Candidate status"
                value={filter}
                onChange={(e) => setFilter(e.target.value)}
              >
                <option value="all">All candidates</option>
                <option value="feasible">Passed</option>
                <option value="rejected">Rejected</option>
              </select>
              <span>{candidates.length} candidates</span>
            </div>
            <div className="candidate-list">
              {candidates.map((c) => (
                <details key={c.id} open={expanded === c.id}>
                  <summary
                    onClick={(e) => {
                      e.preventDefault();
                      setExpanded(expanded === c.id ? "" : c.id);
                    }}
                  >
                    <code>{c.id}</code>
                    <span
                      className={Object.keys(c.rank).length ? "pass" : "fail"}
                    >
                      {Object.keys(c.rank).length
                        ? "Passed"
                        : c.checks
                            .find((k) => !k.passed)
                            ?.name.replaceAll("_", " ")}
                    </span>
                  </summary>
                  <p>
                    {Object.entries(c.parameters)
                      .map(([name, value]) => name + " = " + fmt(value, 4))
                      .join(" · ")}
                  </p>
                  {Object.entries(checkNames).map(([name, label]) => {
                    const check = c.checks.find((k) => k.name === name);
                    return (
                      <div className="check-row" key={name}>
                        <span>{label}</span>
                        <b
                          className={
                            !check ? "" : check.passed ? "pass" : "fail"
                          }
                        >
                          {!check ? "Not run" : check.passed ? "PASS" : "FAIL"}
                        </b>
                        <code>
                          {check
                            ? fmt(check.observed, 6) +
                              " / limit " +
                              fmt(check.limit, 6)
                            : "—"}
                        </code>
                      </div>
                    );
                  })}
                  {c.metrics && (
                    <p>
                      MD {fmt(c.metrics.lengthM, 6)} m · cost{" "}
                      {fmt(c.metrics.costCU, 6)} CU · contact{" "}
                      {fmt(c.metrics.reservoirContactM, 6)} m · DLS{" "}
                      {fmt(c.metrics.maxDlsDegPer30M, 6)}°/30 m
                    </p>
                  )}
                </details>
              ))}
            </div>
          </>
        )}
        {tab === "rankings" && (
          <>
            <h3>Objective comparison</h3>
            <p>
              All feasible candidates are ranked independently. Objective
              metrics and secondary metrics round to 10⁻⁶; remaining ties use
              the candidate ID.
            </p>
            {objectiveOrder.map(({ objective, ids }) => (
              <section key={objective}>
                <h3>{labels[objective]}</h3>
                <p>
                  {objective === "shortest"
                    ? "Length ascending → cost ascending → ID"
                    : objective === "lowestCost"
                      ? "Cost ascending → length ascending → ID"
                      : "Contact descending → cost ascending → ID"}
                </p>
                <div className="table-scroll ranking-table">
                  <table>
                    <thead>
                      <tr>
                        <th>RANK</th>
                        <th>CANDIDATE</th>
                        <th>LENGTH</th>
                        <th>COST</th>
                        <th>CONTACT</th>
                      </tr>
                    </thead>
                    <tbody>
                      {ids.map((c) => (
                        <tr
                          key={c.id}
                          className={c.id === route.id ? "selected" : ""}
                        >
                          <td>
                            {c.rank[objective]}
                            {plan.winners[objective] === c.id
                              ? " · Winner"
                              : ""}
                          </td>
                          <td>{c.id}</td>
                          <td>{fmt(c.metrics!.lengthM, 6)}</td>
                          <td>{fmt(c.metrics!.costCU, 6)}</td>
                          <td>{fmt(c.metrics!.reservoirContactM, 6)}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </section>
            ))}
          </>
        )}
      </div>
    </dialog>
  );
}
