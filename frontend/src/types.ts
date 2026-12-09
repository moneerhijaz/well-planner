import { z } from "zod";
const n = z.number().finite();
const range = z.tuple([n, n]);
export const pointSchema = z.object({ east: n, north: n, depth: n });
const box = z.object({ east: range, north: range, depth: range });
export const optimizationSettingsSchema = z.object({
  method: z.enum(["traditional", "autonomous"]).default("autonomous"),
  maxDlsDegPer100Ft: n.default(8),
  contactFraction: n.default(0.95),
  maxLateralM: n.default(2286),
  resolutionM: n.default(150),
  corridorM: n.default(150),
  maxCorridorM: n.default(450),
  maxEvaluations: n.default(240),
  maxSearchNodes: n.default(12000),
  maxRuntimeS: n.default(120),
  curvatureWeight: n.default(25),
  tortuosityWeight: n.default(2000),
  directionChangeWeight: n.default(10),
  contactToleranceM: n.default(0.1),
});
export type OptimizationSettings = z.infer<typeof optimizationSettingsSchema>;
export const defaultOptimizationSettings = optimizationSettingsSchema.parse({});
export const searchPathSchema = z.object({
  id: z.string(),
  kind: z.enum(["reference", "smoothed", "rejected"]),
  points: z.array(pointSchema),
  corridorM: n,
  reason: z.string(),
});
const bodySchema = z.object({
  id: z.string(),
  center: pointSchema,
  radii: pointSchema,
  amplitude: n,
  phase: n,
});
const midlandBodySchema = bodySchema.extend({
  azimuthDeg: n,
  outlineSegments: n.default(0),
});
export type MidlandBody = z.infer<typeof midlandBodySchema>;
export const scenarioSchema = z.object({
  prohibitedRegions: z.array(box).default([]),
  costlyBeds: z.array(midlandBodySchema).default([]),
  oilPatches: z.array(midlandBodySchema).default([]),
  hasOil: z.boolean().nullish(),
  surface: z
    .object({
      seed: n,
      shape: z.enum(["rolling", "ridges", "flat"]),
      columns: n,
      rows: n,
      depths: z.array(n),
    })
    .nullish(),
  structure: z
    .object({
      northGradient: n,
      eastGradient: n.optional(),
      amplitudeM: n,
      wavelengthM: n,
      phase: n.optional(),
      northAmplitudeM: n.optional(),
      northWavelengthM: n.optional(),
    })
    .nullish(),
  sources: z.array(z.object({ title: z.string(), url: z.string() })).optional(),
  terrain: z
    .object({
      seed: n,
      version: z.string(),
      columns: n,
      rows: n,
      horizons: z.array(z.object({ id: z.string(), depths: z.array(n) })),
      hardBodies: z.array(bodySchema),
      reservoirBody: bodySchema,
    })
    .nullish(),
  id: z.string(),
  units: z.literal("m"),
  bounds: box,
  rigPad: z.object({ east: range, north: range }),
  defaultRig: pointSchema,
  layers: z.array(
    z.object({
      id: z.string(),
      minDepth: n,
      maxDepth: n,
      costRate: n,
      lithology: z.string().nullish(),
      color: z.string().nullish(),
    }),
  ),
  hardRock: box.extend({ costRate: n }),
  reservoir: box.extend({ id: z.string() }),
  planner: z.object({ sampleStepM: n, demoMaxDlsDegPer30M: n, minContactM: n }),
});
export const objectives = [
  "shortest",
  "simple",
  "lowestCost",
  "maxContact",
] as const;
export type Objective = (typeof objectives)[number];
export const labels: Record<Objective, string> = {
  shortest: "Shortest path",
  simple: "Conventional baseline",
  lowestCost: "Minimum cost (near-max contact)",
  maxContact: "Maximum reservoir contact",
};
export const colors: Record<Objective, string> = {
  shortest: "#6dafff",
  simple: "#6dafff",
  lowestCost: "#68dfb2",
  maxContact: "#ffb45e",
};
const station = pointSchema.extend({
  md: n,
  inclinationDeg: n.nullish(),
  azimuthDeg: n.nullish(),
  dlsDegPer100Ft: n.nullish(),
  phase: z.string().nullish(),
  inZone: z.boolean().nullish(),
});
const reviewSchema = z.object({
  halfStepSteeringDifferenceCU: n.default(0),
  halfStepTotalDifferenceCU: n.default(0),
  steps: z.array(
    z.object({
      phase: z.string(),
      reason: z.string(),
      mdStartM: n,
      mdEndM: n,
      tvdStartM: n,
      tvdEndM: n,
      incStartDeg: n,
      incEndDeg: n,
      azimuthDeg: n,
      azimuthTravelDeg: n.default(0),
      lengthM: n,
      costCU: n,
      hardRockM: n,
      contactM: n,
      maxDlsDegPer100Ft: n,
    }),
  ),
  materials: z.array(
    z.object({ name: z.string(), lengthM: n, rateCUPerM: n, costCU: n }),
  ),
  costRank: n,
  efficiencyRank: n,
  contactRank: n,
  feasibleCount: n,
  dominated: z.boolean(),
  maxSurveyStepM: n,
  halfStepCostDifferenceCU: n,
  halfStepContactDifferenceM: n,
  reconstructionErrorM: n,
  materialBalanceM: n,
  costBalanceCU: n,
  minGroundClearanceM: n,
  kickoffMdM: n,
  wellheadTvdM: n,
});
const route = z.object({
  steering: z
    .object({
      bodyId: z.string(),
      sourceRouteId: z.string(),
      amplitudeDeg: n,
      baselineCostCU: n,
      detourCostCU: n,
      savedCostCU: n,
      extraLengthM: n,
      baselineHardRockM: n,
      detourHardRockM: n,
      baselineContactM: n,
      detourContactM: n,
    })
    .nullish(),
  review: reviewSchema.nullish(),
  id: z.string(),
  categories: z.array(z.enum(objectives)),
  points: z.array(station).min(2),
  parameters: z.object({
    kickoffDepth: n,
    landingEast: n,
    detourNorth: n,
    handle: n,
    endEast: n,
    landing: pointSchema.nullish(),
    endpoint: pointSchema.nullish(),
    controlPoints: z.array(pointSchema).nullish(),
    headingDeg: n.nullish(),
    lateralStopReason: z.string().nullish(),
    method: z.string().nullish(),
    referencePath: z.array(pointSchema).nullish(),
    corridorM: n.nullish(),
    maxDeviationM: n.nullish(),
  }),
  metrics: z.object({
    materialCostCU: n.nullish(),
    steeringPenaltyCU: n.nullish(),
    cumulativeCurvatureDeg: n.nullish(),
    squaredCurvaturePerM: n.nullish(),
    directionChanges: n.nullish(),
    contactOfMaximumPercent: n.nullish(),
    runtimeS: n.nullish(),
    approachLengthM: n.nullish(),
    heelMdM: n.nullish(),
    kopM: n.nullish(),
    lateralLengthM: n.nullish(),
    lateralInZoneM: n.nullish(),
    lateralInZonePercent: n.nullish(),
    lengthM: n,
    mdM: n,
    tvdM: n,
    horizontalDisplacementM: n,
    costCU: n,
    hardRockM: n,
    hardRockFraction: n,
    reservoirContactM: n,
    maxDlsDegPer30M: n,
  }),
  materialLengthsM: z.record(z.string(), n),
  calculations: z
    .object({
      integration: z.array(
        z.object({
          index: n,
          east: n,
          north: n,
          depth: n,
          ds: n,
          md: n,
          material: z.string(),
          rate: n,
          cost: n,
          cumulativeCost: n,
          contact: n,
          cumulativeContact: n,
        }),
      ),
      curvature: z.array(
        z.object({
          station: n,
          md: n,
          incomingLength: n,
          outgoingLength: n,
          angleDeg: n,
          dls: n,
        }),
      ),
    })
    .nullish(),
});
export const planSchema = z
  .object({
    optimization: z
      .object({
        settings: optimizationSettingsSchema,
        searchAlgorithm: z.string().default("legacy_grid"),
        generatedMotions: n.default(0),
        rejectedMotions: z.record(z.string(), n).default({}),
        terminalConnections: n.default(0),
        goalPoses: n.default(0),
        discoveredLandings: n.default(0),
        maxContactM: n,
        requiredContactM: n,
        runtimeS: n,
        referenceCount: n,
        referenceAttempts: n,
        referenceRejections: z.record(z.string(), n),
        smoothingAttempts: n,
        expandedNodes: n,
        budgetExhausted: z.boolean(),
        unavailable: z.record(z.string(), z.string()),
        paths: z.array(searchPathSchema),
        pareto: z.array(
          z.object({
            id: z.string(),
            costCU: n,
            contactM: n,
            method: z.string(),
            frontier: z.boolean(),
          }),
        ),
      })
      .nullish(),
    targetComparisons: z
      .array(
        z.object({
          bodyId: z.string(),
          feasibleCount: n,
          maxContactM: n,
          routeId: z.string().nullable(),
          selected: z.boolean(),
        }),
      )
      .default([]),
    scenarioId: z.string(),
    units: z.literal("m"),
    rig: pointSchema,
    alternatives: z.array(route),
    winners: z.partialRecord(z.enum(objectives), z.string()),
    diagnostics: z.object({
      candidateCount: n,
      feasibleCount: n,
      rejectedByReason: z.record(z.string(), n),
    }),
    warnings: z.array(z.string()),
    audit: z
      .object({
        rules: z.array(z.string()),
        candidates: z.array(
          z.object({
            id: z.string(),
            parameters: z.record(z.string(), n),
            checks: z.array(
              z.object({
                name: z.string(),
                passed: z.boolean(),
                observed: n,
                limit: n,
              }),
            ),
            metrics: z
              .object({
                lengthM: n,
                costCU: n,
                reservoirContactM: n,
                maxDlsDegPer30M: n,
              })
              .nullable(),
            rank: z.record(z.string(), n),
          }),
        ),
      })
      .nullish(),
  })
  .superRefine((plan, ctx) => {
    if (
      plan.alternatives.length &&
      (plan.scenarioId.startsWith("midland")
        ? (["lowestCost", "maxContact"] as const)
        : objectives
      ).some((objective) => !plan.winners[objective])
    ) {
      ctx.addIssue({
        code: "custom",
        message: "A nonempty plan must include every objective winner",
      });
    }
    for (const id of Object.values(plan.winners))
      if (!plan.alternatives.some((r) => r.id === id))
        ctx.addIssue({
          code: "custom",
          message: "Winner is missing from alternatives",
        });
    for (const r of plan.alternatives)
      if (
        r.points[0].md !== 0 ||
        r.points.some((p, i) => i > 0 && p.md <= r.points[i - 1].md)
      )
        ctx.addIssue({ code: "custom", message: "Invalid station distances" });
  });
export type Point = z.infer<typeof pointSchema>;
export type Scenario = z.infer<typeof scenarioSchema>;
export type Plan = z.infer<typeof planSchema>;
export type Route = z.infer<typeof route>;
export type Station = z.infer<typeof station>;
export const fmt = (value: number, digits = 0) =>
  value.toLocaleString("en-US", { maximumFractionDigits: digits });
export const routeColor = (r: Route) => colors[r.categories[0]];

export type RockBody = z.infer<typeof bodySchema>;
export const materialNames: Record<string, string> = {
  upper: "Soft rock",
  middle: "Medium-hard rock",
  lower: "Hard rock",
  hardRock: "Very hard rock",
};
