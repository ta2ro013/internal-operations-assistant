import { defineConfig, devices } from "@playwright/test";
import { e2ePort } from "./tests/e2e/compose";

export default defineConfig({
  testDir: "tests/e2e",
  // アプリ一式は Docker Compose で起動する（tests/e2e/global-setup.ts）
  globalSetup: "./tests/e2e/global-setup.ts",
  globalTeardown: "./tests/e2e/global-teardown.ts",
  use: {
    baseURL: `http://localhost:${e2ePort}`,
  },
  projects: [{ name: "chromium", use: { ...devices["Desktop Chrome"] } }],
});
