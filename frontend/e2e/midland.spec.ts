import { test, expect } from "@playwright/test";
import { surfaceDepth, footprintRadius } from "../src/MidlandGeology";
import { scenarioSchema } from "../src/types";

test("three full-lateral alternatives, controls and live optimization", async ({
  page,
}) => {
  test.setTimeout(240000);
  // Read the streamed result in the page; Chromium's inspector can evict large
  // response bodies even though the application consumed them successfully.
  await page.addInitScript(() => {
    const original = window.fetch;
    window.fetch = async (...args) => {
      const response = await original(...args);
      if (String(args[0]).endsWith("/api/v1/plans")) {
        void (async () => {
          const reader = response.clone().body!.getReader();
          const decoder = new TextDecoder();
          let pending = "";
          while (true) {
            const { value, done } = await reader.read();
            pending += decoder.decode(value, { stream: !done });
            const lines = pending.split("\n");
            pending = lines.pop()!;
            for (const line of lines) {
              if (!line.trim()) continue;
              const message = JSON.parse(line);
              if (message.type === "progress") {
                (window as any).__previewIds = [
                  ...((window as any).__previewIds ?? []),
                  ...message.candidates.map((p: any) => p.id),
                ];
              }
              if (message.type === "result")
                (window as any).__completedPlan = message.plan;
            }
            if (done) break;
          }
        })();
      }
      return response;
    };
  });
  await page.goto("/");
  await expect(
    page.getByRole("button", { name: "Generate trajectories" }),
  ).toBeEnabled();
  await expect(page.locator(".midland > header")).toHaveCount(0);
  await expect(page.getByLabel("Midland easting")).toHaveCount(0);
  await expect(page.getByLabel("Midland northing")).toHaveCount(0);
  await expect(page.locator(".mid-view-controls")).not.toHaveAttribute(
    "open",
    "",
  );
  const side = (await page.locator(".mid-sidebar").boundingBox())!;
  const map = (await page.locator(".mid-scene").boundingBox())!;
  expect(side.x + side.width).toBeLessThan(map.x);
  expect(side.height).toBeCloseTo(map.height, 0);
  await expect(page.getByRole("tab")).toHaveCount(0);
  await expect(page.getByLabel("Objective", { exact: true })).toHaveCount(0);
  await expect(page.getByLabel("Terrain shape")).toBeVisible();
  await expect(page.locator('[data-scene-label^="Oil "]')).toHaveCount(1);
  await page.getByRole("button", { name: "Generate trajectories" }).click();
  await expect(page.getByRole("status")).toContainText("Building routes");
  await expect
    .poll(() =>
      page.evaluate(async () => {
        const imp = new Function("url", "return import(url)");
        const { _roots } = await imp(
          "/node_modules/.vite/deps/@react-three_fiber.js",
        );
        const state = _roots
          .get(document.querySelector("canvas"))
          .store.getState();
        return (
          state.scene.getObjectByName("tested-candidate-paths")?.userData
            .candidateCount ?? 0
        );
      }),
    )
    .toBeGreaterThan(0);
  await expect(
    page.getByRole("button", { name: "Evaluating trajectories…" }),
  ).toBeDisabled();
  await expect
    .poll(() =>
      page.evaluate(async () => {
        const imp = new Function("url", "return import(url)");
        const { _roots } = await imp(
          "/node_modules/.vite/deps/@react-three_fiber.js",
        );
        const scene = _roots
          .get(document.querySelector("canvas"))
          .store.getState().scene;
        const lines: any[] = [];
        scene.getObjectByName("building-paths")?.traverse((o: any) => {
          if (o.isLine2) lines.push(o);
        });
        return (
          lines.length === 3 &&
          lines.every(
            (o) =>
              o.geometry.instanceCount ===
              o.geometry.attributes.instanceStart.count,
          )
        );
      }),
    )
    .toBe(true);
  await expect
    .poll(() => page.evaluate(() => !!(window as any).__completedPlan), {
      timeout: 170000,
    })
    .toBe(true);
  const plan = await page.evaluate(() => (window as any).__completedPlan);
  const previewIds = await page.evaluate(
    () => (window as any).__previewIds as string[],
  );
  expect(previewIds.length).toBeGreaterThanOrEqual(
    plan.diagnostics.feasibleCount,
  );
  expect(new Set(previewIds).size).toBe(previewIds.length);
  expect(plan.optimization.searchAlgorithm).toBe("hybrid_astar_3d");
  expect(plan.optimization.generatedMotions).toBeGreaterThan(0);
  expect(plan.optimization.smoothingAttempts).toBe(0);
  expect(plan.alternatives.length).toBeGreaterThanOrEqual(1);
  expect(plan.alternatives.length).toBeLessThanOrEqual(3);
  expect(
    plan.alternatives.some((r: any) => r.parameters.method === "autonomous"),
  ).toBe(true);
  const cheap = plan.alternatives.find(
    (r: any) => r.id === plan.winners.lowestCost,
  );
  const contact = plan.alternatives.find(
    (r: any) => r.id === plan.winners.maxContact,
  );
  expect(cheap.metrics.costCU).toBeLessThanOrEqual(contact.metrics.costCU);
  expect(
    cheap.metrics.reservoirContactM +
      plan.optimization.settings.contactToleranceM,
  ).toBeGreaterThanOrEqual(plan.optimization.requiredContactM);
  expect(
    contact.metrics.reservoirContactM +
      plan.optimization.settings.contactToleranceM,
  ).toBeGreaterThanOrEqual(cheap.metrics.reservoirContactM);
  expect(plan.targetComparisons.some((t: any) => t.selected)).toBe(true);
  expect(Object.keys(plan.winners).sort()).toEqual([
    "lowestCost",
    "maxContact",
    "simple",
  ]);
  await expect(
    page.locator(".mid-table").first().locator("tbody tr"),
  ).toHaveCount(3);
  await expect(
    page.locator(".mid-table").first().locator("tbody tr").last(),
  ).toContainText("Maximum reservoir contact");
  await expect(page.getByText("Shortest path", { exact: true })).toHaveCount(0);
  for (const row of await page
    .locator(".mid-table")
    .first()
    .locator("tbody tr")
    .all()) {
    await expect(row.locator("td").nth(1)).not.toBeEmpty();
    await expect(row.locator("td").nth(2)).not.toBeEmpty();
  }
  await expect(
    page.locator(".mid-table").first().locator("tbody tr").first(),
  ).toContainText("Conventional baseline");
  await expect(page.locator(".mid-recommendation")).toHaveCount(0);
  await expect(
    page.getByRole("img", {
      name: "Cost versus reservoir contact Pareto frontier",
    }),
  ).toBeVisible();
  await page.getByText("Map view", { exact: true }).click();
  await page.getByLabel("Conventional baseline", { exact: true }).uncheck();
  await expect
    .poll(() =>
      page.evaluate(async () => {
        const imp = new Function("url", "return import(url)");
        const { _roots } = await imp(
          "/node_modules/.vite/deps/@react-three_fiber.js",
        );
        let count = 0;
        _roots
          .get(document.querySelector("canvas"))
          .store.getState()
          .scene.traverse((o: any) => {
            if (
              o.name === "objective-route" ||
              o.name === "shared-objective-route"
            )
              count++;
          });
        return count;
      }),
    )
    .toBe(2);
  await page.getByLabel("Conventional baseline", { exact: true }).check();
  await page.getByLabel("Search branches", { exact: true }).check();
  await expect
    .poll(() =>
      page.evaluate(async () => {
        const imp = new Function("url", "return import(url)");
        const { _roots } = await imp(
          "/node_modules/.vite/deps/@react-three_fiber.js",
        );
        return !!_roots
          .get(document.querySelector("canvas"))
          .store.getState()
          .scene.getObjectByName("tested-candidate-paths");
      }),
    )
    .toBe(true);
  await page.getByLabel("Search branches", { exact: true }).uncheck();
  await page.getByText("Map view", { exact: true }).click();
  const review = page.getByRole("region", { name: "Detailed route review" });
  await expect(review).toBeVisible();
  await expect(review.locator("article")).toHaveCount(3);
  expect(
    await review.locator(".review-steps > li").count(),
  ).toBeGreaterThanOrEqual(9);
  await expect(review).toContainText("not dollars");
  await expect(review).toContainText("Numerical checks");
  await expect(review).toContainText("Oil-body target comparison");
  await expect(review).toContainText("3D Hybrid A*");
  await expect(review).not.toContainText(
    "does not make local steering decisions",
  );
  await review
    .getByText(/Every calculation interval/)
    .first()
    .click();
  const ledger = review.locator("article").first().locator("details");
  await expect(ledger.locator("tbody tr")).toHaveCount(50);
  const firstMd = await ledger
    .locator("tbody tr")
    .first()
    .locator("td")
    .first()
    .innerText();
  await ledger.getByRole("button", { name: "Next 50", exact: true }).click();
  expect(
    await ledger.locator("tbody tr").first().locator("td").first().innerText(),
  ).not.toBe(firstMd);
  await review
    .getByText(/Every calculation interval/)
    .first()
    .click();
  await page.evaluate(() => window.scrollTo(0, 0));
  await page.screenshot({
    path: "../docs/midland-clean-workbench.png",
    fullPage: true,
  });
  await page.getByRole("button", { name: "Reset world", exact: true }).click();
  await expect(
    page.getByRole("button", { name: "Generate trajectories" }),
  ).toBeEnabled();
  await expect(page.locator(".mid-recommendation")).toHaveCount(0);
  await expect(
    page.getByRole("button", { name: "Show oil target" }),
  ).toHaveCount(0);
  await expect(
    page.getByRole("button", { name: "Surface view", exact: true }),
  ).toHaveCount(0);
  await page.getByLabel("Terrain seed", { exact: true }).fill("1");
  await page.getByRole("button", { name: "Load seed", exact: true }).click();
  // Seed 1 is empty; the UI skips it without requiring another reset.
  await expect(page.getByLabel("Terrain seed", { exact: true })).toHaveValue(
    "2",
  );
  await expect(page.locator('[data-scene-label^="Oil "]')).toHaveCount(2);
  await page
    .getByLabel("Terrain shape", { exact: true })
    .selectOption("ridges");
  await expect(
    page.getByRole("button", { name: "Reset world", exact: true }),
  ).toBeEnabled();
  await expect(page.locator('[data-scene-label="Bed 1"]')).toBeVisible();
  await page.screenshot({ path: "../docs/midland-ridges.png", fullPage: true });
  await page.setViewportSize({ width: 390, height: 844 });
  expect(
    await page.evaluate(() => document.documentElement.scrollWidth),
  ).toBeLessThanOrEqual(390);
  await page.screenshot({
    path: "../docs/midland-clean-mobile.png",
    fullPage: true,
  });
});

test("move rig preserves the current orbit and surface picking", async ({
  page,
}) => {
  test.setTimeout(240000);
  await page.goto("/");
  await expect(page.locator('[data-scene-label="Bed 1"]')).toBeVisible();
  await page.getByRole("button", { name: "Generate trajectories" }).click();
  await expect(
    page.getByRole("region", { name: "Detailed route review" }),
  ).toBeVisible({ timeout: 170000 });
  await page.locator("canvas").scrollIntoViewIfNeeded();
  const rect = (await page.locator("canvas").boundingBox())!;
  await page.mouse.move(rect.x + rect.width * 0.5, rect.y + rect.height * 0.5);
  await page.mouse.down();
  await page.mouse.move(
    rect.x + rect.width * 0.57,
    rect.y + rect.height * 0.5,
    { steps: 10 },
  );
  await page.mouse.up();
  await page.waitForTimeout(700);
  const cameraState = () =>
    page.evaluate(async () => {
      const imp = new Function("url", "return import(url)");
      const { _roots } = await imp(
        "/node_modules/.vite/deps/@react-three_fiber.js",
      );
      const { camera } = _roots
        .get(document.querySelector("canvas"))
        .store.getState();
      return [
        ...camera.position.toArray(),
        ...camera.quaternion.toArray(),
        camera.zoom,
      ];
    });
  const before = await cameraState();
  await expect(
    page.getByRole("button", { name: "Move rig", exact: true }),
  ).toHaveCount(0);
  const handle = await page.evaluate(async () => {
    const imp = new Function("url", "return import(url)");
    const { _roots } = await imp(
      "/node_modules/.vite/deps/@react-three_fiber.js",
    );
    const { camera, scene } = _roots
      .get(document.querySelector("canvas"))
      .store.getState();
    return scene
      .getObjectByName("rig-drag-handle")
      .position.clone()
      .project(camera)
      .toArray();
  });
  await page.mouse.move(
    rect.x + ((handle[0] + 1) * rect.width) / 2,
    rect.y + ((1 - handle[1]) * rect.height) / 2,
  );
  await expect(page.locator("canvas")).toHaveCSS("cursor", "grab");
  await page.mouse.down();
  const s = scenarioSchema.parse(
    await (await page.request.get("/api/v1/scenarios/midland")).json(),
  );
  const east = 1000 * 0.3048,
    north = 4500 * 0.3048;
  const screen = await page.evaluate(
    async (point) => {
      const imp = new Function("url", "return import(url)");
      const { _roots } = await imp(
        "/node_modules/.vite/deps/@react-three_fiber.js",
      );
      const { Vector3 } = await imp("/node_modules/.vite/deps/three.js");
      const { camera } = _roots
        .get(document.querySelector("canvas"))
        .store.getState();
      return new Vector3(...point).project(camera).toArray();
    },
    [east, -surfaceDepth(s, east, north) + 0.3, north],
  );
  await page.mouse.move(
    rect.x + ((screen[0] + 1) * rect.width) / 2,
    rect.y + ((1 - screen[1]) * rect.height) / 2,
    { steps: 12 },
  );
  await page.mouse.up();
  await page.waitForTimeout(250);
  const afterPlace = await cameraState();
  afterPlace.forEach((n, i) => expect(n).toBeCloseTo(before[i], 4));
  const request = page.waitForRequest((r) => r.url().endsWith("/api/v1/plans"));
  await page.getByRole("button", { name: "Generate trajectories" }).click();
  const moved = (await request).postDataJSON().rig;
  expect(moved.north).toBeGreaterThan(500);
  expect(moved.depth).toBeCloseTo(surfaceDepth(s, moved.east, moved.north), 4);
  await page.getByRole("button", { name: "Center rig", exact: true }).click();
  await expect(page.locator(".mid-recommendation")).toHaveCount(0);
});

test("normal depth: intersecting features, surface occlusion and transparent layers", async ({
  page,
}) => {
  await page.goto("/");
  await expect(page.locator('[data-scene-label="Bed 1"]')).toBeVisible();
  const s = await (await page.request.get("/api/v1/scenarios/midland")).json();
  const result = await page.evaluate(
    async ({ bed, oil }) => {
      const imp = new Function("url", "return import(url)");
      const { _roots } = await imp(
        "/node_modules/.vite/deps/@react-three_fiber.js",
      );
      const { BoxGeometry, MeshBasicMaterial } = await imp(
        "/node_modules/.vite/deps/three.js",
      );
      const { scene, camera, gl } = _roots
        .get(document.querySelector("canvas"))
        .store.getState();
      const bands: any[] = [];
      scene.traverse((o: any) => {
        if (o.isMesh || o.isLine || o.isLineSegments) o.visible = false;
        if (o.name === "formation-band") bands.push(o);
      });
      const materials = bands.map((o) => ({
        alphaToCoverage: o.material.alphaToCoverage,
        opacity: o.material.opacity,
        minAlpha: Math.min(
          ...Array.from({ length: o.geometry.attributes.color.count }, (_, i) =>
            o.geometry.attributes.color.getW(i),
          ),
        ),
        maxAlpha: Math.max(
          ...Array.from({ length: o.geometry.attributes.color.count }, (_, i) =>
            o.geometry.attributes.color.getW(i),
          ),
        ),
        depthTest: o.material.depthTest,
        depthWrite: o.material.depthWrite,
        order: o.renderOrder,
      }));
      for (const [id, offset] of [
        [bed, -25],
        [oil, 25],
      ] as const) {
        const mesh = scene.getObjectByName(id);
        mesh.geometry = new BoxGeometry(100, 100, 100);
        mesh.position.set(offset, 0, offset);
        mesh.visible = true;
      }
      function pixel(x: number, z: number) {
        camera.position.set(x, 0, z);
        camera.lookAt(0, 0, 0);
        camera.updateMatrixWorld();
        gl.render(scene, camera);
        const c = gl.getContext(),
          p = new Uint8Array(4);
        c.readPixels(
          Math.floor(c.drawingBufferWidth / 2),
          Math.floor(c.drawingBufferHeight / 2),
          1,
          1,
          c.RGBA,
          c.UNSIGNED_BYTE,
          p,
        );
        return Array.from(p);
      }
      const pixels = [
        [0, 500],
        [0, -500],
        [500, 0],
        [-500, 0],
      ].map(([x, z]) => pixel(x, z));
      const ground = scene.getObjectByName("midland-ground");
      ground.geometry = new BoxGeometry(200, 200, 200);
      ground.position.set(0, 0, 0);
      ground.material = new MeshBasicMaterial({ color: 0x0000ff });
      ground.visible = true;
      const blocked = pixel(0, 500);
      // The ground blocks both features, regardless of submission order.
      ground.renderOrder = -100;
      scene.getObjectByName(oil).renderOrder = 100;
      const reordered = pixel(0, 500);
      const band = bands[0];
      band.geometry = new BoxGeometry(300, 300, 300);
      band.visible = true;
      band.material.vertexColors = false;
      band.material.opacity = 0.22;
      band.material.color.set(0xff0000);
      band.material.needsUpdate = true;
      const blended = pixel(0, 500);
      band.renderOrder = -200;
      const swapped = pixel(0, 500);
      const opposite = pixel(0, -500);
      return {
        pixels,
        blocked,
        reordered,
        materials,
        blended,
        swapped,
        opposite,
      };
    },
    { bed: s.costlyBeds[0].id, oil: s.oilPatches[0].id },
  );
  for (const i of [0, 2])
    expect(result.pixels[i][1]).toBeGreaterThan(result.pixels[i][0] + 20);
  for (const i of [1, 3])
    expect(result.pixels[i][0]).toBeGreaterThan(result.pixels[i][1] + 20);
  expect(result.blocked[0]).toBe(0);
  expect(result.blocked[1]).toBe(0);
  expect(result.blocked[2]).toBeGreaterThan(200);
  expect(result.reordered).toEqual(result.blocked);
  // Both the red translucent layer and blue object behind it contribute.
  expect(result.blended[0]).toBeGreaterThan(20);
  expect(result.blended[2]).toBeGreaterThan(20);
  expect(result.swapped).toEqual(result.blended);
  expect(result.opposite).toEqual(result.blended);
  expect(result.materials).toHaveLength(11);
  expect(result.materials[0].maxAlpha).toBe(1);
  expect(result.materials[10].maxAlpha).toBe(1);
  for (const m of result.materials) {
    expect(m.alphaToCoverage && m.depthTest && m.depthWrite).toBe(true);
    expect(m.opacity).toBe(1);
    expect(m.minAlpha).toBeGreaterThanOrEqual(0.219);
    expect(m.minAlpha).toBeLessThan(0.5);
    expect(m.order).toBe(0);
  }
});

test("traditional settings and complete capped laterals", async ({ page }) => {
  test.setTimeout(90000);
  await page.goto("/");
  await page.getByLabel("Planning method").selectOption("traditional");
  await page.getByText("Planning constraints", { exact: true }).click();
  await expect(
    page.getByLabel("Maximum trajectory evaluations", { exact: true }),
  ).toHaveValue("240");
  await expect(
    page.getByLabel("3D search state budget", { exact: true }),
  ).toHaveValue("12000");
  await expect(
    page.getByLabel("Search time budget seconds", { exact: true }),
  ).toHaveValue("120");
  await page
    .getByLabel("Maximum trajectory evaluations", { exact: true })
    .fill("12");
  await page
    .getByLabel("Minimum contact % of maximum", { exact: true })
    .fill("100");
  await page.getByLabel("Maximum lateral ft", { exact: true }).fill("1000");
  const request = page.waitForRequest((r) => r.url().endsWith("/api/v1/plans"));
  await page.getByRole("button", { name: "Generate trajectories" }).click();
  const legend = page.getByRole("status");
  await expect(legend).toContainText("Blue: Conventional baseline");
  await expect(legend).toContainText("Green: Minimum cost (near-max contact)");
  await expect(legend).toContainText("Orange: Maximum reservoir contact");
  const input = (await request).postDataJSON();
  expect(input.settings.method).toBe("traditional");
  expect(input.settings.contactFraction).toBe(1);
  expect(input.settings.maxLateralM).toBeCloseTo(304.8);
  await expect(
    page.getByRole("region", { name: "Trajectory comparison" }),
  ).toBeVisible({ timeout: 170000 });
  const comparison = page.getByRole("region", {
    name: "Trajectory comparison",
  });
  await expect(comparison).toContainText("Total wellbore reservoir contact ft");
  await expect(comparison).toContainText("Productive lateral contact ft");
  await expect(comparison).toContainText("Approach / landing contact ft");
  await expect(
    comparison.getByRole("button", {
      name: "Conventional baseline",
      exact: true,
    }),
  ).toHaveCSS("color", "rgb(109, 175, 255)");
  await expect(
    comparison.getByRole("button", {
      name: "Minimum cost (near-max contact)",
      exact: true,
    }),
  ).toHaveCSS("color", "rgb(104, 223, 178)");
  await expect(
    comparison.getByRole("button", {
      name: "Maximum reservoir contact",
      exact: true,
    }),
  ).toHaveCSS("color", "rgb(255, 180, 94)");
  const geology = scenarioSchema.parse(
    await (await page.request.get("/api/v1/scenarios/midland")).json(),
  );
  const oil = geology.oilPatches[0];
  expect(oil.outlineSegments).toBe(32);
  for (let i = 0; i < 32; i++) {
    const a = (i * 2 * Math.PI) / 32,
      b = ((i + 1) * 2 * Math.PI) / 32;
    const x =
      (Math.cos(a) * footprintRadius(oil, a) +
        Math.cos(b) * footprintRadius(oil, b)) /
      2;
    const y =
      (Math.sin(a) * footprintRadius(oil, a) +
        Math.sin(b) * footprintRadius(oil, b)) /
      2;
    expect(footprintRadius(oil, Math.atan2(y, x))).toBeCloseTo(
      Math.hypot(x, y),
      10,
    );
  }
  await expect(
    page.getByRole("region", { name: "Trajectory comparison" }),
  ).toContainText("maximum lateral length");
  await expect(
    page.getByRole("region", { name: "Trajectory comparison" }),
  ).toContainText("0 expanded states");
});
