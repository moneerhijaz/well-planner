import { useState } from "react";
import { fmt, type Route, type Scenario, type Plan } from "./types";
const FT = 0.3048;
const ft = (n: number) => fmt(n / FT, 2);
function IntervalAudit({ route }: { route: Route }) {
  const [open, setOpen] = useState(false),
    [page, setPage] = useState(0);
  const rows = route.calculations?.integration ?? [];
  return (
    <details onToggle={(e) => setOpen(e.currentTarget.open)}>
      <summary>
        Every calculation interval · {rows.length.toLocaleString()} records
      </summary>
      {open && (
        <>
          <p>
            Each row ends at the listed MD. Material crossings split survey
            intervals; lengths are along-hole MD, not straight endpoint
            distance. Contact is integrated over the actual well intersections
            with oil. Rate × length in feet gives each cost increment.
          </p>
          <div className="audit-pagination">
            <button disabled={!page} onClick={() => setPage(page - 1)}>
              Previous 50
            </button>
            <span>
              {page * 50 + 1}–{Math.min(rows.length, (page + 1) * 50)} of{" "}
              {rows.length}
            </span>
            <button
              disabled={(page + 1) * 50 >= rows.length}
              onClick={() => setPage(page + 1)}
            >
              Next 50
            </button>
          </div>
          <div className="mid-table">
            <table>
              <thead>
                <tr>
                  {[
                    "End MD ft",
                    "Length ft",
                    "Material",
                    "CU/ft",
                    "Cost CU",
                    "Cumulative CU",
                    "Total wellbore contact ft",
                  ].map((h) => (
                    <th key={h}>{h}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {rows.slice(page * 50, (page + 1) * 50).map((r) => (
                  <tr key={r.index}>
                    <td>{ft(r.md)}</td>
                    <td>{ft(r.ds)}</td>
                    <td>
                      {r.material === "hardRock" ? "Costly bed" : r.material}
                    </td>
                    <td>{fmt(r.rate * FT, 6)}</td>
                    <td>{fmt(r.cost, 4)}</td>
                    <td>{fmt(r.cumulativeCost, 2)}</td>
                    <td>{ft(r.contact)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}
    </details>
  );
}
export default function MidlandReview({
  entries,
  s,
  plan,
}: {
  entries: {
    label: string;
    route: Route;
    category: "simple" | "lowestCost" | "maxContact";
  }[];
  s: Scenario;
  plan: Plan;
}) {
  return (
    <section className="mid-review" aria-label="Detailed route review">
      <h2>Detailed route review</h2>
      <p>
        The planner evaluated {plan.diagnostics.candidateCount} continuous
        trajectory constructions; {plan.diagnostics.feasibleCount} passed
        validation. Traditional planning uses
        vertical/build/hold/landing/lateral sections. Autonomous planning
        searches continuous position, inclination and azimuth with 3D Hybrid A*.
        Every search movement is a straight hold or a circular turn that already
        respects the dogleg limit. The path is not snapped to a grid.
      </p>
      <p>
        A shared search tree explores different reservoir entry positions and
        directions, and can accept additional entry poses discovered inside the
        oil. Terminal connections use two tangent circular arcs, checked against
        the same curvature and geological constraints. The search can combine
        multiple turning sections within a route-wide steering envelope.
        Material and steering costs guide expansion; completed wells are
        independently validated and ranked using their full lateral and actual
        oil contact. Position/orientation bins and distance guidance bound the
        search; global optimality is not established.
      </p>
      <p>
        Autonomous approaches are limited to 180° of total bending, 180° of
        accumulated heading change above 10° inclination, and 360° of
        accumulated bend-plane changes. Meaningful steering sections last at
        least 100 ft; corrections below 1° are exempt. Upward travel is allowed
        only inside oil, up to 105° inclination. These are planning assumptions
        in addition to the selected dogleg limit, not equipment ratings.
        Straight holds and continued bends remain available; the same limits
        apply to terminal connections. Equipment-specific torque, drag, casing
        and hydraulics checks are still required to establish field feasibility.
      </p>
      <p>
        Minimum cost (near-max contact) must achieve at least{" "}
        {fmt((plan.optimization?.settings.contactFraction ?? 0.95) * 100, 1)}%
        of the greatest validated total wellbore reservoir contact. Maximum
        reservoir contact uses lower total cost to break ties within{" "}
        {ft(plan.optimization?.settings.contactToleranceM ?? 0.1)} ft. Shared
        winners are reported honestly. These are best feasible results within
        the configured resolution and budget, not a proof of global optimality.
      </p>
      <p>
        Rejected candidates:{" "}
        {Object.entries(plan.diagnostics.rejectedByReason)
          .map(([reason, count]) => `${reason.replaceAll("_", " ")}: ${count}`)
          .join("; ") || "none"}
        . Each rejection is counted at its first failed check.
      </p>
      <h3>Oil-body target comparison</h3>
      <p>
        For each oil body, compare the reachable contact of routes that can land
        inside it, then choose the largest achievable contact regardless of
        cost. Body volume alone does not determine reachable contact. Contact
        across connected oil footprints is counted once where bodies overlap.
      </p>
      <div className="mid-table target-comparison">
        <table>
          <thead>
            <tr>
              <th>Oil body</th>
              <th>Feasible routes</th>
              <th>Maximum total wellbore contact ft</th>
              <th>Target choice</th>
            </tr>
          </thead>
          <tbody>
            {plan.targetComparisons.map((t) => (
              <tr key={t.bodyId}>
                <td>{t.bodyId.replace("oil-", "Oil ")}</td>
                <td>{t.feasibleCount}</td>
                <td>{ft(t.maxContactM)}</td>
                <td>
                  {t.selected
                    ? "Maximum-contact target"
                    : t.feasibleCount
                      ? "Compared"
                      : "No reachable candidate"}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {entries.map(({ label, route, category }) => {
        const r = route.review,
          m = route.metrics;
        if (!r) return null;
        return (
          <article key={category}>
            <h3>{label}</h3>
            <p>
              {category === "simple"
                ? "Conventional baseline selected for minimal steering complexity. Its lateral is extended to the first legitimate boundary or engineering limit."
                : category === "maxContact"
                  ? `Selected for greatest total wellbore reservoir contact, using lower total cost only within the defined contact tie tolerance. Contact rank ${r.contactRank} of ${r.feasibleCount}.`
                  : `Selected for lowest complete-well cost among validated trajectories with at least ${ft(plan.optimization?.requiredContactM ?? 0)} ft of reservoir contact. Cost per contact foot is reported but is not the optimization objective.`}
            </p>
            {route.steering && (
              <div className="steering-comparison">
                <h4>
                  Why steer around{" "}
                  {route.steering.bodyId.replace("bed-", "Bed ")}?
                </h4>
                <p>
                  The direct approach costs{" "}
                  {fmt(route.steering.baselineCostCU, 2)} CU for{" "}
                  {ft(route.steering.baselineContactM)} ft of oil contact. The
                  detour costs {fmt(route.steering.detourCostCU, 2)} CU for{" "}
                  {ft(route.steering.detourContactM)} ft: a saving of{" "}
                  {fmt(route.steering.savedCostCU, 2)} CU despite adding{" "}
                  {ft(route.steering.extraLengthM)} ft of drilling.
                </p>
                <p>
                  Costly-bed exposure falls from{" "}
                  {ft(route.steering.baselineHardRockM)} to{" "}
                  {ft(route.steering.detourHardRockM)} ft. The planner bends{" "}
                  {route.steering.amplitudeDeg > 0 ? "right" : "left"} first,
                  with a {Math.abs(route.steering.amplitudeDeg)}° azimuth
                  excursion, then returns to the original heading. It lengthens
                  the inclined section and starts the build earlier to preserve
                  the landing. The saved material cost exceeds the extra
                  distance cost; a more expensive detour would be discarded.
                </p>
              </div>
            )}
            {r.dominated && (
              <p className="review-caution">
                Another feasible candidate costs no more and has at least as
                much oil contact, with a strict improvement in one measure. This
                route is included as the conventional baseline; it is not the
                economically preferred route on those two measures.
              </p>
            )}
            <p>
              Total cost: <strong>{fmt(m.costCU, 2)} CU</strong> ÷{" "}
              {ft(m.reservoirContactM)} ft of total wellbore reservoir contact ={" "}
              <strong>
                {fmt(m.costCU / (m.reservoirContactM / FT), 4)} CU/contact ft
              </strong>
              . Productive lateral fraction is {ft(m.lateralInZoneM!)} ÷{" "}
              {ft(m.lateralLengthM!)} × 100 = {fmt(m.lateralInZonePercent!, 2)}
              %. A longer well is not automatically more costly: the rate of the
              crossed material matters.
            </p>
            <p>
              Total wellbore reservoir contact: {ft(m.reservoirContactM)} ft ={" "}
              {ft(m.lateralInZoneM ?? 0)} ft of productive lateral contact +{" "}
              {ft(Math.max(0, m.reservoirContactM - (m.lateralInZoneM ?? 0)))}{" "}
              ft of approach and landing contact.
            </p>
            <p>
              MD starts at zero at the rig; TVD uses the common terrain datum.
              The wellhead is at {ft(r.wellheadTvdM)} ft datum TVD. Kickoff is{" "}
              {ft(r.kickoffMdM)} ft MD and {ft(m.kopM!)} ft datum TVD. These
              depths are not interchangeable on elevated terrain.
            </p>
            <ol className="review-steps">
              {r.steps.map((step, i) => (
                <li key={i}>
                  <h4>
                    {step.phase === "build"
                      ? i === 1
                        ? "Initial build"
                        : "Landing build"
                      : step.phase[0].toUpperCase() + step.phase.slice(1)}
                  </h4>
                  <p>{step.reason}</p>
                  <p>
                    MD {ft(step.mdStartM)} → {ft(step.mdEndM)} ft; TVD{" "}
                    {ft(step.tvdStartM)} → {ft(step.tvdEndM)} ft. Inclination{" "}
                    {fmt(step.incStartDeg, 2)}° → {fmt(step.incEndDeg, 2)}°;
                    initial azimuth {fmt(step.azimuthDeg, 2)}° clockwise from
                    north; accumulated heading change at ≥10° inclination{" "}
                    {fmt(step.azimuthTravelDeg, 2)}°. Length {ft(step.lengthM)}{" "}
                    ft, cost {fmt(step.costCU, 2)} CU, costly-bed footage{" "}
                    {ft(step.hardRockM)} ft, reservoir contact in this section{" "}
                    {ft(step.contactM)} ft, maximum DLS{" "}
                    {fmt(step.maxDlsDegPer100Ft, 3)}°/100 ft.
                  </p>
                </li>
              ))}
            </ol>
            <h4>Where the cost comes from</h4>
            <p>
              Sum of material footage × rate per foot. Displayed values are
              rounded; calculations use full precision. A costly bed overrides
              the host formation rate once, including where beds overlap; oil
              presence does not add a second drilling rate.
            </p>
            <div className="mid-table">
              <table>
                <thead>
                  <tr>
                    <th>Material</th>
                    <th>Footage ft</th>
                    <th>Rate CU/ft</th>
                    <th>Cost CU</th>
                  </tr>
                </thead>
                <tbody>
                  {r.materials.map((x) => (
                    <tr key={x.name}>
                      <td>{x.name === "hardRock" ? "Costly bed" : x.name}</td>
                      <td>{ft(x.lengthM)}</td>
                      <td>{fmt(x.rateCUPerM * FT, 6)}</td>
                      <td>{fmt(x.costCU, 2)}</td>
                    </tr>
                  ))}
                </tbody>
                <tfoot>
                  <tr>
                    <th>Total</th>
                    <td>{ft(m.mdM)}</td>
                    <td></td>
                    <td>{fmt(m.materialCostCU ?? m.costCU, 2)}</td>
                  </tr>
                </tfoot>
              </table>
            </div>
            <p>
              Material cost {fmt(m.materialCostCU ?? m.costCU, 2)} CU + steering
              penalty {fmt(m.steeringPenaltyCU ?? 0, 2)} CU = {fmt(m.costCU, 2)}{" "}
              CU. Steering penalty = curvature weight × ∫κ ds + tortuosity
              weight × ∫κ² ds + reversal weight × significant turning-direction
              reversals. Maximum DLS remains a hard constraint.
            </p>
            {route.parameters.referencePath && (
              <p>
                Permitted reference deviation:{" "}
                {ft(route.parameters.corridorM ?? 0)} ft; maximum validated
                deviation: {ft(route.parameters.maxDeviationM ?? 0)} ft. Raw
                references and the deviation corridor can be enabled in Map
                view.
              </p>
            )}
            <h4>Numerical checks</h4>
            <ul>
              <li>
                Survey spacing ≤ {ft(r.maxSurveyStepM)} ft. Reconstructing
                positions from MD/inclination/azimuth differs by at most{" "}
                {r.reconstructionErrorM.toExponential(2)} m.
              </li>
              <li>
                Material length sum versus MD:{" "}
                {r.materialBalanceM.toExponential(2)} m difference. Material
                cost sum versus material total:{" "}
                {r.costBalanceCU.toExponential(2)} CU difference.
              </li>
              <li>
                Recalculating at half the survey spacing changes cost by{" "}
                {fmt(r.halfStepCostDifferenceCU, 6)} CU and full-well oil
                contact by {fmt(r.halfStepContactDifferenceM / FT, 6)} ft.
                Steering penalty changes by{" "}
                {fmt(r.halfStepSteeringDifferenceCU, 8)} CU; total cost
                discrepancy is bounded by {fmt(r.halfStepTotalDifferenceCU, 8)}{" "}
                CU. These are convergence checks, not guarantees of zero
                intersection error.
              </li>
              <li>
                Maximum DLS {fmt((m.maxDlsDegPer30M * 30.48) / 30, 3)}°/100 ft
                versus the configured limit{" "}
                {fmt(
                  plan.optimization?.settings.maxDlsDegPer100Ft ??
                    (s.planner.demoMaxDlsDegPer30M * 30.48) / 30,
                  3,
                )}
                °/100 ft. Sampled trajectory clearance below ground is at least{" "}
                {fmt(r.minGroundClearanceM / FT, 4)} ft, including the start at
                ground.
              </li>
            </ul>
            <IntervalAudit route={route} />
          </article>
        );
      })}
      <h3>Engineering basis and practical limits</h3>
      <p>
        Survey displacement uses minimum curvature: dogleg β is the angle
        between adjacent unit tangents, RF = 2 tan(β/2) / β (RF → 1 for a
        straight interval), and Δposition = ΔMD × RF × (u₁ + u₂) / 2. DLS = β in
        degrees × 100 / ΔMD in feet. A constant build rate B has radius 18,000 /
        (πB) ft. The 30 m and 100 ft DLS units are converted explicitly; they
        are not identical. See{" "}
        <a
          href="https://romanshor.github.io/Introduction-to-Drilling-Engineering/main/chapters/chapter12_dd_calculations.html"
          target="_blank"
          rel="noreferrer"
        >
          directional survey calculations
        </a>
        .
      </p>
      <p>
        Detected material boundaries are refined to 1 mm along MD on short
        survey chords. Very thin tangent crossings may be missed between
        samples. Oil contact requires both footprint membership and the dipping
        60-ft target window. Laterals continue to the first footprint/window
        exit, prohibited volume, world/terrain boundary, or configured maximum
        length. The final station is within 1 mm of the detected boundary. No
        minimum-contact or half-length truncation is used.
      </p>
      <p>
        The assigned CU/m rates are relative cost weights, not dollars or a
        calibrated field estimate. Real well cost includes drilling time and
        rate of penetration, rig and service rates, trips, bits, fluids,
        casing/cement, completions and downtime; these are not calculated here.
        The{" "}
        <a
          href="https://www.eia.gov/analysis/studies/drilling/pdf/upstream.pdf"
          target="_blank"
          rel="noreferrer"
        >
          EIA upstream cost study
        </a>{" "}
        documents those cost drivers (2016 context, not current pricing).
      </p>
      <p>
        A DLS check alone does not establish drillability. BHA capability,
        torque/drag, hydraulics, hole stability, casing passage, survey
        uncertainty and well separation require additional engineering checks.
        The path follows regional dip, not live geosteering, and geometric
        contact does not predict production or reserves. See{" "}
        <a
          href="https://www.slb.com/resource-library/oilfield-review/defining-series/defining-directional-drilling"
          target="_blank"
          rel="noreferrer"
        >
          SLB directional drilling practices
        </a>
        . No field-calibrated geology or operating-cost data has been supplied.
      </p>
    </section>
  );
}
