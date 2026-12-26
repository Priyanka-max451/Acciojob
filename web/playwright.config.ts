import { defineConfig } from "@playwright/test";
export default defineConfig({
  testDir: "tests",
  workers: 1,
  timeout: 240000,
  expect: { timeout: 65000 },
  use: {
    baseURL: process.env.GENIE_WEB_URL || "http://127.0.0.1:3118",
    viewport: { width: 1440, height: 950 },
    screenshot: "only-on-failure",
  },
  webServer: process.env.GENIE_WEB_URL
    ? undefined
    : {
        command: "npm run start -- --hostname 127.0.0.1 --port 3118",
        url: "http://127.0.0.1:3118",
        reuseExistingServer: false,
        timeout: 80000,
      },
});
