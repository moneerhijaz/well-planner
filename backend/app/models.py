from typing import Literal
from pydantic import BaseModel, ConfigDict, Field


class Model(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)


class Point(Model):
    east: float
    north: float
    depth: float


class OptimizationSettings(Model):
    method: Literal["traditional", "autonomous"] = "autonomous"
    maxDlsDegPer100Ft: float = Field(default=8, ge=1, le=15)
    contactFraction: float = Field(default=0.95, ge=0.1, le=1)
    maxLateralM: float = Field(default=2286, ge=30.48, le=6096)
    resolutionM: float = Field(default=150, ge=50, le=400)
    corridorM: float = Field(default=150, ge=10, le=600)
    maxCorridorM: float = Field(default=450, ge=10, le=1200)
    maxEvaluations: int = Field(default=240, ge=8, le=2000)
    maxSearchNodes: int = Field(default=12000, ge=200, le=120000)
    maxRuntimeS: float = Field(default=120, ge=2, le=600)
    curvatureWeight: float = Field(default=25, ge=0, le=10000)
    tortuosityWeight: float = Field(default=2000, ge=0, le=1000000)
    directionChangeWeight: float = Field(default=10, ge=0, le=10000)
    contactToleranceM: float = Field(default=0.1, ge=0.001, le=1)


class PlanRequest(Model):
    scenarioId: str = Field(max_length=80)
    rig: Point
    settings: OptimizationSettings | None = None


class Station(Point):
    md: float
    inclinationDeg: float | None = None
    azimuthDeg: float | None = None
    dlsDegPer100Ft: float | None = None
    phase: str | None = None
    inZone: bool | None = None


class IntegrationRecord(Model):
    index: int
    east: float
    north: float
    depth: float
    ds: float
    md: float
    material: str
    rate: float
    cost: float
    cumulativeCost: float
    contact: float
    cumulativeContact: float


class CurvatureRecord(Model):
    station: int
    md: float
    incomingLength: float
    outgoingLength: float
    angleDeg: float
    dls: float


class Calculations(Model):
    integration: list[IntegrationRecord]
    curvature: list[CurvatureRecord]


class Parameters(Model):
    kickoffDepth: float
    landingEast: float
    detourNorth: float
    handle: float
    endEast: float
    landing: Point | None = None
    endpoint: Point | None = None
    controlPoints: list[Point] | None = None
    headingDeg: float | None = None
    lateralStopReason: str | None = None
    method: str | None = None
    referencePath: list[Point] | None = None
    corridorM: float | None = None
    maxDeviationM: float | None = None


class Metrics(Model):
    materialCostCU: float | None = None
    steeringPenaltyCU: float | None = None
    cumulativeCurvatureDeg: float | None = None
    squaredCurvaturePerM: float | None = None
    directionChanges: int | None = None
    contactOfMaximumPercent: float | None = None
    runtimeS: float | None = None
    approachLengthM: float | None = None
    heelMdM: float | None = None
    kopM: float | None = None
    lateralLengthM: float | None = None
    lateralInZoneM: float | None = None
    lateralInZonePercent: float | None = None
    lengthM: float
    mdM: float
    tvdM: float
    horizontalDisplacementM: float
    costCU: float
    hardRockM: float
    hardRockFraction: float
    reservoirContactM: float
    maxDlsDegPer30M: float


Objective = Literal["shortest", "simple", "lowestCost", "maxContact"]


class ReviewStep(Model):
    phase: str
    reason: str
    mdStartM: float
    mdEndM: float
    tvdStartM: float
    tvdEndM: float
    incStartDeg: float
    incEndDeg: float
    azimuthDeg: float
    azimuthTravelDeg: float = 0
    lengthM: float
    costCU: float
    hardRockM: float
    contactM: float
    maxDlsDegPer100Ft: float


class ReviewMaterial(Model):
    name: str
    lengthM: float
    rateCUPerM: float
    costCU: float


class RouteReview(Model):
    halfStepSteeringDifferenceCU: float = 0
    halfStepTotalDifferenceCU: float = 0
    steps: list[ReviewStep]
    materials: list[ReviewMaterial]
    costRank: int
    efficiencyRank: int
    contactRank: int
    feasibleCount: int
    dominated: bool
    maxSurveyStepM: float
    halfStepCostDifferenceCU: float
    halfStepContactDifferenceM: float
    reconstructionErrorM: float
    materialBalanceM: float
    costBalanceCU: float
    minGroundClearanceM: float
    kickoffMdM: float
    wellheadTvdM: float


class SteeringDecision(Model):
    bodyId: str
    sourceRouteId: str
    amplitudeDeg: float
    baselineCostCU: float
    detourCostCU: float
    savedCostCU: float
    extraLengthM: float
    baselineHardRockM: float
    detourHardRockM: float
    baselineContactM: float
    detourContactM: float


class Alternative(Model):
    steering: SteeringDecision | None = None
    review: RouteReview | None = None
    id: str
    categories: list[Objective]
    parameters: Parameters
    points: list[Station]
    metrics: Metrics
    materialLengthsM: dict[str, float]
    calculations: Calculations | None = None


class Diagnostics(Model):
    candidateCount: int
    feasibleCount: int
    rejectedByReason: dict[str, int]


class DecisionCheck(Model):
    name: str
    passed: bool
    observed: float
    limit: float


class CandidateAudit(Model):
    id: str
    checks: list[DecisionCheck]
    metrics: Metrics | None
    rank: dict[str, int]
    parameters: dict[str, float]


class SearchAudit(Model):
    candidates: list[CandidateAudit]
    rules: list[str]


class TargetComparison(Model):
    bodyId: str
    feasibleCount: int
    maxContactM: float
    routeId: str | None
    selected: bool


class ParetoPoint(Model):
    id: str
    costCU: float
    contactM: float
    method: str
    frontier: bool


class SearchPath(Model):
    id: str
    kind: Literal["reference", "smoothed", "rejected"]
    points: list[Point]
    corridorM: float
    reason: str


class OptimizationReport(Model):
    searchAlgorithm: str = "legacy_grid"
    generatedMotions: int = 0
    rejectedMotions: dict[str, int] = Field(default_factory=dict)
    terminalConnections: int = 0
    goalPoses: int = 0
    discoveredLandings: int = 0
    paths: list[SearchPath] = []
    settings: OptimizationSettings
    maxContactM: float
    requiredContactM: float
    runtimeS: float
    referenceCount: int
    referenceAttempts: int
    referenceRejections: dict[str, int]
    smoothingAttempts: int
    expandedNodes: int
    budgetExhausted: bool
    unavailable: dict[str, str]
    pareto: list[ParetoPoint]


class PlanResponse(Model):
    optimization: OptimizationReport | None = None
    targetComparisons: list[TargetComparison] = []
    scenarioId: str
    units: Literal["m"]
    rig: Point
    alternatives: list[Alternative]
    winners: dict[Objective, str]
    diagnostics: Diagnostics
    warnings: list[str]
    audit: SearchAudit | None = None


class Bounds(Model):
    east: tuple[float, float]
    north: tuple[float, float]
    depth: tuple[float, float]


class RigPad(Model):
    east: tuple[float, float]
    north: tuple[float, float]


class Layer(Model):
    color: str | None = None
    lithology: str | None = None
    id: str
    minDepth: float
    maxDepth: float
    costRate: float


class HardRock(Bounds):
    costRate: float


class Reservoir(Bounds):
    id: str


class PlannerSettings(Model):
    sampleStepM: float
    demoMaxDlsDegPer30M: float
    minContactM: float


class Horizon(Model):
    id: str
    depths: list[float]


class RockBody(Model):
    id: str
    center: Point
    radii: Point
    amplitude: float
    phase: float


class Terrain(Model):
    seed: int
    version: str
    columns: int
    rows: int
    horizons: list[Horizon]
    hardBodies: list[RockBody]
    reservoirBody: RockBody


class Surface(Model):
    seed: int
    shape: Literal["rolling", "ridges", "flat"]
    columns: int
    rows: int
    depths: list[float]


class Structure(Model):
    eastGradient: float = 0
    phase: float = 0
    northAmplitudeM: float = 0
    northWavelengthM: float = 1
    northGradient: float
    amplitudeM: float
    wavelengthM: float


class Source(Model):
    title: str
    url: str


class MidlandBody(RockBody):
    outlineSegments: int = Field(default=0, ge=0, le=128)
    azimuthDeg: float = 0


class ScenarioResponse(Model):
    prohibitedRegions: list[Bounds] = []
    costlyBeds: list[MidlandBody] = []
    oilPatches: list[MidlandBody] = []
    hasOil: bool | None = None
    surface: Surface | None = None
    structure: Structure | None = None
    sources: list[Source] = []
    id: str
    units: Literal["m"]
    bounds: Bounds
    rigPad: RigPad
    defaultRig: Point
    layers: list[Layer]
    hardRock: HardRock
    reservoir: Reservoir
    planner: PlannerSettings

    terrain: Terrain | None = None
