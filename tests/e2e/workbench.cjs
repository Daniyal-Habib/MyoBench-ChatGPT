// Run after building the static UI. Use an ephemeral workspace and an unprivileged loopback port.
const { chromium } = require("../../web/node_modules/@playwright/test");
const { mkdtempSync, readFileSync, rmSync } = require("node:fs");
const { once } = require("node:events");
const { spawn } = require("node:child_process");
const { tmpdir } = require("node:os");
const { join } = require("node:path");
const { setTimeout: delay } = require("node:timers/promises");
const assert = require("node:assert/strict");
const home = mkdtempSync(join(tmpdir(), "myobench-test-"));
const port = process.env.QA_PORT || "8017";
const url = "http://127.0.0.1:" + port;
let server;
async function start() {
  if (await fetch(url + "/api/v1/health").catch(() => null))
    throw Error("Set QA_PORT to a free local port");
  server = spawn(
    process.env.PYTHON ||
      (process.platform === "win32" ? ".venv/Scripts/python.exe" : ".venv/bin/python"),
    [
      "-m",
      "uvicorn",
      "myobench.api:app",
      "--host",
      "127.0.0.1",
      "--port",
      port,
      "--log-level",
      "error",
    ],
    { env: { ...process.env, MYOBENCH_HOME: home }, stdio: "inherit" },
  );
  for (let i = 0; i < 180; i++) {
    if (server.exitCode !== null) throw Error("Server exited");
    if ((await fetch(url + "/api/v1/health").catch(() => null))?.ok) return;
    await delay(180);
  }
  throw Error("Server timed out");
}
async function stop() {
  if (server && server.exitCode === null) {
    const stopped = once(server, "exit");
    server.kill("SIGTERM");
    await stopped;
  }
}
async function run() {
  await start();
  const browser = await chromium.launch({
    channel: process.env.BROWSER_CHANNEL || undefined,
  });
  const errors = [];
  const p = await browser.newPage({
    viewport: { width: 1440, height: 920 },
    colorScheme: "light",
  });
  p.on("pageerror", (error) => errors.push(error.message));
  p.setDefaultTimeout(9000);
  const btn = (name) => p.getByRole("button", { name, exact: true });
  const nav = (name) =>
    p.locator("nav").getByRole("button", { name, exact: true }).click();
  const screenshot = async (name) => {
    if (!process.env.QA_SCREENSHOTS) return;
    await p.evaluate(() => document.fonts.ready);
    await p.screenshot({
      path: join(process.env.QA_SCREENSHOTS, name + ".png"),
      animations: "disabled",
    });
  };
  try {
    await p.goto(url);
    await p
      .getByRole("img", { name: /event rates/i })
      .first()
      .waitFor();
    await p.locator("meter").first().waitFor();
    await p.waitForLoadState("networkidle");
    await screenshot("overview");
    await btn("Toggle theme").click();
    await p.locator('html[data-theme="dark"]').waitFor();
    await nav("Measurement Auditor");
    await p.getByText("Component measurements", { exact: true }).waitFor();
    await screenshot("audit");
    await btn("Toggle theme").click();
    await btn("Import dataset").click();
    await p
      .locator("input[type=file]")
      .setInputFiles("data/examples/sgcb-measurements.csv");
    await p
      .getByLabel("Source URL or identifier")
      .fill("Ensembl SGCB annotated exons");
    await p.getByLabel("License").fill("Ensembl terms");
    await p.getByLabel(/checked reuse/).check();
    await btn("Confirm import").click();
    await p.getByText("Observations", { exact: true }).waitFor();
    await p.getByLabel("Filter records").fill("ENSE");
    await p.locator("th button").first().click();
    await btn("Analyze").click();
    await btn("Run analysis").click();
    await p.getByText("All descriptive statistics").first().waitFor();
    await nav("Comparisons");
    await btn("Save experiment").click();
    await p
      .getByRole("dialog")
      .getByLabel("Name", { exact: true })
      .fill("QA comparison");
    await btn("Save & run").click();
    await p.getByRole("link", { name: "PDF", exact: true }).waitFor();
    await stop();
    await start();
    await p.goto(url);
    await nav("Experiments");
    await p.getByText("QA comparison", { exact: true }).first().waitFor();
    const download = p.waitForEvent("download");
    await p.getByRole("link", { name: "PDF", exact: true }).click();
    const pdf = readFileSync(await (await download).path());
    assert.equal(pdf.subarray(0, 4).toString(), "%PDF");
    await nav("Overview");
    await p.setViewportSize({ width: 390, height: 844 });
    await p
      .getByRole("img", { name: /event rates/i })
      .first()
      .waitFor();
    assert.equal(
      await p.evaluate(
        () => document.documentElement.scrollWidth <= innerWidth,
      ),
      true,
    );
    await btn("Toggle sidebar").click();
    await nav("Gene Explorer");
    await p.getByLabel("Search genes").fill("SGCB");
    await p.keyboard.press("Control+k");
    await p.getByRole("dialog").waitFor();
    await p.keyboard.press("Escape");
    assert.deepEqual(errors, []);
    console.log(
      "Browser workflow passed including process restart and PDF download.",
    );
  } catch (error) {
    console.error((await p.locator("body").innerText()).slice(0, 800), errors);
    throw error;
  } finally {
    await browser.close();
  }
}
run()
  .catch((e) => {
    console.error(e);
    process.exitCode = 1;
  })
  .finally(async () => {
    await stop();
    rmSync(home, { recursive: true, force: true });
  });
