import { defineConfig } from "@playwright/test";
import { mkdtempSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
const url = "http://127.0.0.1:8074";
export default defineConfig({
  testDir: "tests",
  testMatch: /.*\.spec\.ts/,
  workers: 1,
  timeout: 45000,
  use: {
    colorScheme: "light",
    baseURL: url,
    channel: process.env.MYOBENCH_BROWSER || undefined,
    viewport: { width: 1360, height: 900 },
  },
  webServer: {
    command:
      "cd .. && \"${UV_PROJECT_ENVIRONMENT:-.venv}/bin/python\" -m uvicorn myobench.api:app --host 127.0.0.1 --port 8074",
    url: url + "/api/v1/health",
    env: { MYOBENCH_HOME: mkdtempSync(join(tmpdir(), "myobench-ui-")) },
    reuseExistingServer: false,
  },
});
