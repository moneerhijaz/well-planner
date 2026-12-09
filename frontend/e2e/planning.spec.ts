import { test, expect } from "@playwright/test";
import { surfacePoint } from "../src/terrain";
import { scenarioSchema } from "../src/types";

test.beforeEach(async ({ page }) => {
  await page.route("**/api/v1/scenarios/generated", async (route) => {
    const response = await route.fetch({
      url: route.request().url() + "?seed=42",
    });
    await route.fulfill({ response });
  });
});

test("real planner: comparison, objective, selection, playback, moved rig and export", async ({
  page,
}) => {
  const errors: string[] = [];
  page.on("pageerror", (e) => errors.push(e.message));
  await page.goto("/");
  await expect(
    page.getByRole("button", { name: "Generate trajectories" }),
  ).toBeEnabled();
  await page.getByRole("button", { name: "Generate trajectories" }).click();
  await expect(
    page.getByText("Plan ready · demo constraints passed"),
  ).toBeVisible();
  await expect(page.locator("tbody tr")).toHaveCount(3);
  await expect(page.locator("canvas")).toBeVisible();
  await expect(page.locator(".recommendation h3")).toHaveText("Lowest cost");
  await page.getByRole("radio", { name: "Maximum contact" }).check();
  await expect(page.locator(".recommendation h3")).toHaveText(
    "Maximum contact",
  );
  await page.getByRole("button", { name: "Inspect recommended route" }).click();
  await expect(page.locator(".detail-title")).toContainText("Maximum contact");
  await page
    .getByRole("button", { name: "Play trajectory", exact: true })
    .click();
  await expect(page.locator(".percent")).not.toHaveText("0%");
  await page
    .getByRole("button", { name: "Pause trajectory", exact: true })
    .click();
  const paused = await page.locator(".percent").innerText();
  await page.waitForTimeout(250);
  await expect(page.locator(".percent")).toHaveText(paused);
  await page.getByRole("button", { name: "Reset playback" }).click();
  await expect(page.locator(".percent")).toHaveText("0%");
  const download = page.waitForEvent("download");
  await page.getByRole("button", { name: "Export plan" }).click();
  expect((await download).suggestedFilename()).toBe("well-plan.json");
  await page.screenshot({
    path: "../docs/drillpath-desktop.png",
    fullPage: true,
  });
  await page.getByRole("spinbutton", { name: "Easting" }).fill("450");
  await expect(
    page.getByText("Inputs changed · regenerate paths"),
  ).toBeVisible();
  await expect(page.locator(".route-select")).toHaveCount(0);
  await expect(
    page.getByRole("button", { name: "Play trajectory", exact: true }),
  ).toBeDisabled();
  const response = page.waitForResponse(
    (r) => r.url().endsWith("/api/v1/plans") && r.request().method() === "POST",
  );
  await page.getByRole("button", { name: "Generate trajectories" }).click();
  const plan = await (await response).json();
  expect(plan.rig.east).toBe(450);
  expect(
    plan.alternatives.every(
      (r: { points: { east: number }[] }) => r.points[0].east === 450,
    ),
  ).toBe(true);
  await expect(
    page.getByText("Plan ready · demo constraints passed"),
  ).toBeVisible();
  await page.getByRole("button", { name: "Reset rig" }).click();
  await expect(page.getByRole("spinbutton", { name: "Easting" })).toHaveValue(
    "200",
  );
  expect(errors).toEqual([]);
});

test("slow requests cannot overwrite new inputs; errors are recoverable", async ({
  page,
}) => {
  await page.goto("/");
  await expect(
    page.getByRole("button", { name: "Generate trajectories" }),
  ).toBeEnabled();
  await page.route("**/api/v1/plans", async (route) => {
    const response = await route.fetch();
    await new Promise((resolve) => setTimeout(resolve, 800));
    await route.fulfill({ response }).catch(() => {});
  });
  await page.getByRole("button", { name: "Generate trajectories" }).click();
  await page.getByRole("spinbutton", { name: "Northing" }).fill("1000");
  await page.waitForTimeout(1600);
  await expect(
    page.getByText("Inputs changed · regenerate paths"),
  ).toBeVisible();
  await expect(page.locator(".route-select")).toHaveCount(0);
  await page.unroute("**/api/v1/plans");
  await page.route("**/api/v1/plans", (r) =>
    r.fulfill({
      status: 500,
      json: { detail: "Planning failed; retry or check server logs" },
    }),
  );
  await page.getByRole("button", { name: "Generate trajectories" }).click();
  await expect(page.getByRole("alert")).toContainText("Planning failed");
  await page.unroute("**/api/v1/plans");
  await page.getByRole("button", { name: "Generate trajectories" }).click();
  await expect(
    page.getByText("Plan ready · demo constraints passed"),
  ).toBeVisible();
  await page.getByRole("spinbutton", { name: "Easting" }).fill("9999");
  await expect(
    page.getByRole("button", { name: "Generate trajectories" }),
  ).toBeDisabled();
  await expect(page.getByRole("alert")).toContainText("East must be between");
});

test("mobile numeric workflow", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/");
  await expect(
    page.getByRole("button", { name: "Generate trajectories" }),
  ).toBeEnabled();
  await page.getByRole("button", { name: "Generate trajectories" }).click();
  await expect(
    page.getByText("Plan ready · demo constraints passed"),
  ).toBeVisible();
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth,
    ),
  ).toBe(true);
  await expect(page.locator("canvas")).toBeVisible();
  await page.waitForTimeout(300);
  await page.screenshot({
    path: "../docs/drillpath-mobile.png",
    fullPage: true,
  });
});

test("scene orbit, pad picking, and layer visibility", async ({ page }) => {
  await page.goto("/");
  await expect(page.locator("canvas")).toBeVisible();
  await expect(
    page.getByRole("button", { name: "Place rig in scene" }),
  ).toBeEnabled();
  const canvas = page.locator("canvas");
  const rect = (await canvas.boundingBox())!;
  const before = await canvas.screenshot();
  await page.mouse.move(rect.x + rect.width * 0.5, rect.y + rect.height * 0.55);
  await page.mouse.down();
  await page.mouse.move(
    rect.x + rect.width * 0.65,
    rect.y + rect.height * 0.58,
    { steps: 12 },
  );
  await page.mouse.up();
  await page.waitForTimeout(300);
  const after = await canvas.screenshot();
  expect(before.equals(after)).toBe(false);
  await expect(page.getByRole("spinbutton", { name: "Easting" })).toHaveValue(
    "200",
  );
  await page.getByRole("button", { name: "Home view" }).click();
  await page.getByRole("button", { name: "Place rig in scene" }).click();
  const { PerspectiveCamera, Vector3 } = await import("three");
  const bounds = (await canvas.boundingBox())!;
  const camera = new PerspectiveCamera(
    45,
    bounds.width / bounds.height,
    1,
    20000,
  );
  const factor = Math.max(1, bounds.height / bounds.width);
  camera.position.set(
    1200 + 2450 * factor,
    -750 + 2650 * factor,
    800 + 2850 * factor,
  );
  camera.lookAt(1200, -750, 800);
  camera.updateMatrixWorld();
  const scenario = scenarioSchema.parse(
    await (
      await page.request.get("/api/v1/scenarios/generated?seed=42")
    ).json(),
  );
  const surface = surfacePoint(scenario, 300, 900);
  const p = new Vector3(300, -surface.depth, 900).project(camera);
  await page.mouse.click(
    bounds.x + ((p.x + 1) * bounds.width) / 2,
    bounds.y + ((1 - p.y) * bounds.height) / 2,
  );
  await expect(
    page.getByRole("button", { name: "Place rig in scene" }),
  ).toBeVisible();
  expect(
    Number(
      await page.getByRole("spinbutton", { name: "Easting" }).inputValue(),
    ),
  ).toBeCloseTo(300, -2);
  expect(
    Number(
      await page.getByRole("spinbutton", { name: "Northing" }).inputValue(),
    ),
  ).toBeCloseTo(900, -2);
  await page.getByRole("button", { name: "Layers on" }).click();
  await expect(page.getByRole("button", { name: "Layers off" })).toBeVisible();
});

test("no WebGL still permits numerical planning", async ({ page }) => {
  await page.addInitScript(() => {
    const original = HTMLCanvasElement.prototype.getContext;
    HTMLCanvasElement.prototype.getContext = function (
      ...args: Parameters<typeof original>
    ) {
      if (String(args[0]).includes("webgl")) return null;
      return original.apply(this, args);
    };
  });
  await page.goto("/");
  await expect(
    page.getByText(/3D rendering is unavailable|WebGL unavailable/),
  ).toBeVisible();
  await page.getByRole("button", { name: "Generate trajectories" }).click();
  await expect(
    page.getByText("Plan ready · demo constraints passed"),
  ).toBeVisible();
  await expect(page.locator("tbody tr")).toHaveCount(3);
});

test("empty and malformed planner responses are explicit", async ({ page }) => {
  await page.goto("/");
  await expect(
    page.getByRole("button", { name: "Generate trajectories" }),
  ).toBeEnabled();
  await page.route("**/api/v1/plans", (r) =>
    r.fulfill({
      json: {
        scenarioId: "synthetic-01",
        units: "m",
        rig: { east: 200, north: 800, depth: 0 },
        alternatives: [],
        winners: {},
        diagnostics: {
          candidateCount: 108,
          feasibleCount: 0,
          rejectedByReason: { demo_curvature: 108 },
        },
        warnings: [],
      },
    }),
  );
  await page.getByRole("button", { name: "Generate trajectories" }).click();
  await expect(page.getByText("No sampled route passed")).toBeVisible();
  await page.unroute("**/api/v1/plans");
  await page.route("**/api/v1/plans", (r) =>
    r.fulfill({ json: { alternatives: "invalid" } }),
  );
  await page.getByRole("button", { name: "Generate trajectories" }).click();
  await expect(page.getByRole("alert")).toContainText("unexpected schema");
  await page.unroute("**/api/v1/plans");
  await page.route("**/api/v1/plans", async (route) => {
    const response = await route.fetch();
    const data = await response.json();
    delete data.winners.lowestCost;
    await route.fulfill({ json: data });
  });
  await page.getByRole("button", { name: "Generate trajectories" }).click();
  await expect(page.getByRole("alert")).toContainText("unexpected schema");
});

test("calculation records, decision tree, rankings and heatmap", async ({
  page,
}) => {
  await page.goto("/");
  await expect(page.locator("header")).toHaveCount(0);
  await expect(page.locator("body")).not.toContainText(
    "Every route tells a story",
  );
  await expect(page.locator("body")).not.toContainText("DRILLPATH");
  await page.getByRole("button", { name: "Generate trajectories" }).click();
  await expect(
    page.getByText("Plan ready · demo constraints passed"),
  ).toBeVisible();
  await page.getByRole("button", { name: "Calculations & decisions" }).click();
  await expect(page.getByRole("dialog")).toBeVisible();
  await expect(
    page.getByRole("heading", { name: "Material cost calculation" }),
  ).toBeVisible();
  await expect(
    page.getByRole("heading", { name: "Curvature calculation" }),
  ).toBeVisible();
  await page.getByRole("button", { name: "Next", exact: true }).click();
  await expect(page.getByText(/Page 2/)).toBeVisible();
  await page.getByLabel("Calculation type").selectOption("curvature");
  await expect(
    page.getByRole("columnheader", { name: "DLS (°/30 m)", exact: true }),
  ).toBeVisible();
  await page.getByRole("button", { name: "Candidate decisions" }).click();
  await expect(page.locator(".tree-node")).toHaveCount(7);
  await expect(page.locator(".candidate-list details")).toHaveCount(192);
  await page.getByRole("button", { name: "Objective rankings" }).click();
  await expect(page.locator(".ranking-table")).toHaveCount(3);
  await page.screenshot({
    path: "../docs/calculation-pane.png",
    fullPage: true,
  });
  await page.keyboard.press("Escape");
  await expect(page.getByRole("dialog")).toHaveCount(0);
  await page.getByRole("button", { name: "Heatmap off" }).click();
  await expect(page.locator(".obstruction-legend")).toContainText(
    "Very hard rock in the way",
  );
  await expect(page.getByRole("button", { name: "Layers on" })).toBeDisabled();
  await expect(page.getByLabel("Layer scan depth")).toHaveCount(0);
  await page.screenshot({ path: "../docs/heatmap.png", fullPage: true });
  await page.getByRole("button", { name: "Layer scan off" }).click();
  await expect(page.getByRole("button", { name: "Heatmap off" })).toBeVisible();
  await page.getByLabel("Layer scan depth").fill("1100");
  await expect(page.locator(".heatmap-controls")).toContainText("1100 m");
  await page.getByRole("button", { name: "Layer scan on" }).click();
  await expect(page.getByLabel("Layer scan depth")).toHaveCount(0);
});

test("refresh generates new geology and full-surface rig locations work", async ({
  page,
}) => {
  await page.unroute("**/api/v1/scenarios/generated");
  const first = page.waitForResponse(
    (r) =>
      r.url().endsWith("/api/v1/scenarios/generated") && r.status() === 200,
  );
  await page.goto("/");
  const s1 = await (await first).json();
  const second = page.waitForResponse(
    (r) =>
      r.url().endsWith("/api/v1/scenarios/generated") && r.status() === 200,
  );
  await page.reload();
  const s2 = await (await second).json();
  expect(s1.id).not.toBe(s2.id);
  expect(s1.terrain.horizons[0].depths).not.toEqual(
    s2.terrain.horizons[0].depths,
  );
  await page.getByRole("spinbutton", { name: "Easting" }).fill("2350");
  await page.getByRole("spinbutton", { name: "Northing" }).fill("1500");
  await expect(
    page.getByRole("button", { name: "Generate trajectories" }),
  ).toBeEnabled();
  const response = page.waitForResponse((r) =>
    r.url().endsWith("/api/v1/plans"),
  );
  await page.getByRole("button", { name: "Generate trajectories" }).click();
  const result = await (await response).json();
  expect(result.rig.east).toBe(2350);
  expect(result.rig.north).toBe(1500);
  expect(result.diagnostics.candidateCount).toBe(192);
  expect(result.scenarioId).toBe(s2.id);
  await expect(page.getByRole("alert")).toHaveCount(0);
});

test("formation randomization clears plans and objectives remain locked until planning", async ({
  page,
}) => {
  await page.unroute("**/api/v1/scenarios/generated");
  await page.goto("/");
  await expect(
    page.getByRole("button", { name: "Generate trajectories" }),
  ).toBeEnabled();
  for (const radio of await page.getByRole("radio").all())
    await expect(radio).toBeDisabled();
  const generate = await page
    .getByRole("button", { name: "Generate trajectories" })
    .boundingBox();
  const objective = await page.locator("fieldset").boundingBox();
  expect(generate!.y).toBeLessThan(objective!.y);
  await page.getByRole("button", { name: "Generate trajectories" }).click();
  await expect(
    page.getByText("Plan ready · demo constraints passed"),
  ).toBeVisible();
  for (const radio of await page.getByRole("radio").all())
    await expect(radio).toBeEnabled();
  const response = page.waitForResponse((r) =>
    r.url().endsWith("/api/v1/scenarios/generated"),
  );
  await page.getByRole("button", { name: "Randomize formation data" }).click();
  expect((await response).status()).toBe(200);
  await expect(page.locator(".route-select")).toHaveCount(0);
  for (const radio of await page.getByRole("radio").all())
    await expect(radio).toBeDisabled();
});

test("objective controls and selected rows use the rendered route colors", async ({
  page,
}) => {
  await page.goto("/");
  await page.getByRole("button", { name: "Generate trajectories" }).click();
  await expect(
    page.getByText("Plan ready · demo constraints passed"),
  ).toBeVisible();
  const options = page.locator(".objective");
  const colors = await options.evaluateAll((nodes) =>
    nodes.map((n) =>
      getComputedStyle(n).getPropertyValue("--route-color").trim(),
    ),
  );
  expect(new Set(colors).size).toBe(3);
  for (const [i, label] of [
    "Shortest path",
    "Lowest cost",
    "Maximum contact",
  ].entries()) {
    await page.getByRole("radio", { name: label }).check();
    await expect(options.nth(i)).toHaveClass(/chosen/);
    await page
      .getByRole("button", { name: "Inspect recommended route" })
      .click();
    const row = page.locator("tbody tr.selected");
    expect(
      await row.evaluate((n) =>
        getComputedStyle(n).getPropertyValue("--route-color").trim(),
      ),
    ).toBe(colors[i]);
  }
});
