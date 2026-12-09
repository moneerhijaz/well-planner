import { defineConfig } from "@playwright/test";
export default defineConfig({
  testDir: "./e2e",
  // Midland is the only exposed UI; legacy view specs remain as historical records.
  testMatch: "**/midland.spec.ts",

  timeout: 60000,
  expect: { timeout: 15000 },
  workers: 1,
  use: {
    baseURL: "http://127.0.0.1:5173",
    viewport: { width: 1536, height: 1100 },
    screenshot: "only-on-failure",
    launchOptions: {
      args: [
        "--enable-webgl",
        "--use-gl=angle",
        "--use-angle=swiftshader",
        "--enable-unsafe-swiftshader",
      ],
    },
  },
  reporter: "list",
});
