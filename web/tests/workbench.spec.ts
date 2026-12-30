import { test, expect } from "@playwright/test";
test("navigate through all workspaces, inspect a source and toggle appearance", async ({
  page,
}) => {
  const failures: string[] = [];
  page.on("pageerror", (e) => failures.push(e.message));
  page.on("response", (e) => {
    if (e.status() >= 400) failures.push(e.status() + " " + e.url());
  });
  await page.goto("/");
  await expect(
    page.getByRole("heading", { name: "Research overview" }),
  ).toBeVisible();
  await expect(page.locator(".forest svg")).toBeVisible();
  await page.locator(".forest g[tabindex]").first().press("Enter");
  await expect(page.getByRole("dialog")).toContainText("events");
  await page.keyboard.press("Escape");
  await page.getByLabel("Toggle theme").click();
  await expect(page.locator("html")).toHaveAttribute("data-theme", "dark");
  await page.keyboard.press("Control+k");
  await page.getByPlaceholder("Find a page, dataset or gene").fill("SGCB");
  await page.keyboard.press("Enter");
  await expect(
    page.getByRole("heading", { name: /SGCB/ }).first(),
  ).toBeVisible();
  for (const name of await page.locator("nav button").allTextContents()) {
    await page
      .locator("nav")
      .getByRole("button", { name, exact: true })
      .click();
    await expect(page.locator("h1")).toBeVisible();
    await expect(page.getByRole("alert").filter({ hasText: /\S/ })).toHaveCount(
      0,
    );
  }
  await page.setViewportSize({ width: 390, height: 844 });
  await page.getByLabel("Toggle sidebar").click();
  await page.getByRole("button", { name: "Overview", exact: true }).click();
  await expect(page.locator(".forest svg")).toBeVisible();
  expect(
    await page.evaluate(() => document.documentElement.scrollWidth),
  ).toBeLessThanOrEqual(390);
  expect(failures).toEqual([]);
});
test("import a non-biological table, analyze, save, reopen and export", async ({
  page,
}) => {
  await page.goto("/");
  await page.getByRole("button", { name: "Import dataset" }).click();
  await page.locator("input[type=file]").setInputFiles({
    name: "software-test.csv",
    mimeType: "text/csv",
    buffer: Buffer.from("x,y\n1,2\n2,8\n3,4\n4,6\n"),
  });
  await page
    .getByLabel("Source URL or identifier")
    .fill("https://example.org/test-only");
  await page.getByLabel("License").fill("CC0-1.0");
  await page.getByLabel(/I checked reuse/).check();
  await page.getByRole("button", { name: "Confirm import" }).click();
  await expect(page.getByText("1–4 of 4 records")).toBeVisible();
  await page.getByRole("button", { name: "x ↕" }).click();
  await page.getByLabel("Filter records").fill("8");
  await expect(page.getByText("1–1 of 1 records")).toBeVisible();
  await page.getByRole("button", { name: "Analyze", exact: true }).click();
  await page.getByRole("button", { name: "Run analysis" }).click();
  await expect(page.getByText("2.5", { exact: true }).first()).toBeVisible();
  await page.getByLabel("Distribution plot").first().selectOption("Violin");
  const violin = page.getByRole("img", { name: /Violin plot/ }).first();
  await expect(violin).toBeVisible();
  await expect(violin.locator("polygon")).toHaveAttribute("points", /^54,/);
  await page
    .getByRole("combobox", { name: "Analysis", exact: true })
    .selectOption("confidence");
  await page.getByLabel(/verified independence/).check();
  await page.getByRole("button", { name: "Run analysis" }).click();
  await expect(page.getByText("lower", { exact: true })).toBeVisible();
  await page.getByRole("button", { name: "Save experiment" }).click();
  await page.getByRole("button", { name: "Save & run" }).click();
  await expect(
    page.getByRole("link", { name: "PDF", exact: true }),
  ).toBeVisible();
  await page.reload();
  await expect(
    page.getByRole("link", { name: "JSON", exact: true }),
  ).toBeVisible();
  await page.locator("nav").getByRole("button", { name: "Reports" }).click();
  await page.getByLabel(/software-test/).check();
  const download = page.waitForEvent("download");
  await page.getByRole("button", { name: "Build report" }).click();
  expect((await download).suggestedFilename()).toContain(".pdf");
});
test("export both chart formats, inspect overlaps and check missing measurements", async ({
  page,
}) => {
  const errors: string[] = [];
  page.on("pageerror", (e) => errors.push(e.message));
  await page.goto("/");
  const chart = page.locator("figure").filter({ has: page.locator(".forest") });
  await chart.locator("summary").click();
  for (const type of ["PNG", "SVG"]) {
    const [file] = await Promise.all([
      page.waitForEvent("download"),
      chart.getByRole("button", { name: type, exact: true }).click(),
    ]);
    expect(await file.failure()).toBeNull();
    expect(file.suggestedFilename()).toMatch(
      new RegExp("\\." + type + "$", "i"),
    );
  }
  const navigate = (name: string) =>
    page.locator("nav").getByRole("button", { name, exact: true }).click();
  await navigate("Pareto Analysis");
  await page.getByLabel("Plot zoom").press("ArrowRight");
  await expect(page.getByText(/Zoom · 1.5/)).toBeVisible();
  await page
    .getByRole("group", { name: "Pareto frontier" })
    .getByRole("button")
    .first()
    .press("Enter");
  await expect(page.getByRole("dialog")).toContainText("dominated_by");
  await page.keyboard.press("Escape");
  await navigate("Uncertainty");
  await page
    .getByLabel("Published study", { exact: true })
    .selectOption("kenjo");
  await expect(
    page.getByRole("heading", { name: "Sample size coverage" }),
  ).toBeVisible();
  await expect(
    page.getByRole("figure", { name: "Measurement availability" }),
  ).toContainText("Missing");
  expect(errors).toEqual([]);
});

test("wide tables window columns and offer full keyboard access", async ({
  page,
}) => {
  await page.goto("/");
  await page.getByRole("button", { name: "Import dataset" }).click();
  const names = Array.from({ length: 48 }, (_, i) => "field_" + i);
  await page.locator("input[type=file]").setInputFiles({
    name: "wide-software-test.csv",
    mimeType: "text/csv",
    buffer: Buffer.from(
      [names.join(","), names.map((_, i) => i).join(",")].join("\n"),
    ),
  });
  await page
    .getByLabel("Source URL or identifier")
    .fill("https://example.org/software-test");
  await page.getByLabel("License").fill("CC0-1.0");
  await page.getByLabel(/I checked reuse/).check();
  await page.getByRole("button", { name: "Confirm import" }).click();
  const grid = page.getByRole("region", { name: "Dataset observations" });
  await expect(grid.locator("th").first()).toHaveText(/field_0 /);
  expect(await grid.locator("th").count()).toBeLessThan(48);
  await grid.evaluate((el) => {
    el.scrollLeft = el.scrollWidth;
  });
  await expect(grid.locator("th").last()).toHaveText(/field_47 /);
  await expect(grid.locator("td[aria-colindex='48']")).toHaveText("47");
  await page.getByLabel(/Render all columns/).check();
  await expect(grid.locator("th")).toHaveCount(48);
});

test("clinical summaries retain source units, denominators and CI types", async ({
  page,
}) => {
  await page.goto("/");
  await page.getByRole("button", { name: /Open LGMD R4 · Biomarkers/ }).click();
  const endpoint = page.getByLabel("Clinical endpoint", { exact: true });
  await expect(endpoint).toHaveValue("SGCB protein");
  await endpoint.selectOption("NSAD");
  await expect(
    page.getByRole("group", { name: "NSAD · mean (points)" }),
  ).toBeVisible();
  await expect(
    page.getByRole("button", {
      name: /Cohort 2 · Year 2 · 0.5 points · No CI/,
    }),
  ).toBeVisible();
  await page.getByLabel(/Assume independent participants/).check();
  await expect(endpoint).toHaveValue("NSAD");
  await expect(
    page.getByRole("button", {
      name: /Cohort 1 · Year 1 · 5.7 points · 95% CI/,
    }),
  ).toBeVisible();
  await expect(
    page.getByRole("button", {
      name: /Cohort 2 · Year 2 · 0.5 points · No CI/,
    }),
  ).toBeVisible();
  await page
    .getByLabel("Published study", { exact: true })
    .selectOption("fortify");
  await endpoint.selectOption("Serum CK");
  await expect(
    page.getByRole("group", { name: /Serum CK · LSMD/ }),
  ).toContainText("99% published CI");
  await expect(
    page.getByText("-2,055.6", { exact: true }).first(),
  ).toBeVisible();
  await expect(page.getByLabel("Interval method")).toHaveCount(0);
  await page
    .getByRole("group", { name: /Serum CK · LSMD/ })
    .getByRole("button")
    .press("Enter");
  await expect(page.getByRole("dialog")).toContainText("43164410");
});
test("publication sensitivity, annual frontier, summary and transcript audit", async ({
  page,
}) => {
  await page.goto("/");
  await page.getByRole("button", { name: "LNPDB coverage" }).click();
  await expect(
    page.getByRole("heading", { name: "Leave one publication out" }),
  ).toBeVisible();
  await expect(page.getByText("19,528", { exact: true })).toBeVisible();
  await page
    .getByRole("button", { name: "Inspect publication counts" })
    .click();
  await page.getByRole("button", { name: "Annual frontier" }).click();
  await page.getByLabel("Maximize coverage").selectOption("records");
  await expect(
    page.getByRole("group", { name: "Pareto frontier" }),
  ).toBeVisible();
  await page.getByRole("button", { name: "Analyze counts" }).click();
  await page.getByRole("button", { name: "Run analysis" }).click();
  await expect(page.getByLabel("Distribution plot").first()).toBeVisible();
  await page
    .locator("nav")
    .getByRole("button", { name: "Measurement Auditor" })
    .click();
  await page.getByText("Compare published transcript lengths").click();
  await page.getByRole("button", { name: "FKRP", exact: true }).click();
  await expect(page.getByLabel("Dataset", { exact: true })).toHaveValue(
    "length-fkrp",
  );
});

test("map a renamed column, fix a server validation error and export quality at 390px", async ({
  page,
}) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/");
  await page.getByLabel("Toggle theme").click();
  await expect(page.locator("html")).toHaveAttribute("data-theme", "dark");
  await page.getByRole("button", { name: "Import dataset" }).click();
  const dialog = page.getByRole("dialog");
  await dialog.locator("input[type=file]").setInputFiles({
    name: "quality-demo.csv",
    mimeType: "text/csv",
    buffer: Buffer.from(
      "events,n,year,group,invalid\n2,10,2021,A,0\n3,14,2022,B,0\n",
    ),
  });
  const role = (name: string) =>
    dialog.getByRole("combobox", { name, exact: true });
  await expect(role("Mapping preset")).toHaveValue("custom");
  await role("Mapping preset").selectOption("counts");
  await expect(role("Metric")).toHaveValue("events");
  await expect(role("Denominator")).toHaveValue("n");
  await expect(role("Year")).toHaveValue("year");
  await expect(role("Group").locator('option[value="events"]')).toBeDisabled();
  await dialog.getByLabel("Column events", { exact: true }).fill("recorded");
  await expect(role("Metric").locator("option:checked")).toHaveText("recorded");
  await role("Denominator").selectOption("invalid");
  await role("Group").selectOption("");
  await dialog
    .getByLabel("Source URL or identifier")
    .fill("https://example.org/software-quality");
  await dialog.getByLabel("License").fill("CC0-1.0");
  await dialog.getByLabel(/I checked reuse/).check();
  expect(await dialog.evaluate((el) => el.scrollWidth <= el.clientWidth)).toBe(
    true,
  );
  const submit = dialog.getByRole("button", { name: "Confirm import" });
  const rejected = page.waitForResponse((response) =>
    response.url().endsWith("/datasets/import"),
  );
  await submit.click();
  const failure = await rejected;
  expect(failure.status()).toBe(422);
  await expect(dialog.getByRole("alert")).toHaveText(
    (await failure.json()).detail,
  );
  await role("Denominator").selectOption("n");
  const sent = page.waitForRequest((req) =>
    req.url().endsWith("/datasets/import"),
  );
  await submit.click();
  const body = (await sent).postDataJSON();
  expect(body.preset).toBe("counts");
  expect(body.roles).toEqual({
    metric: "recorded",
    denominator: "n",
    year: "year",
  });
  expect(body.types.recorded).toBe("number");
  await expect(
    page.getByRole("heading", { name: /Column roles · Counts/ }),
  ).toBeVisible();
  expect(
    await page.evaluate(() => document.documentElement.scrollWidth),
  ).toBeLessThanOrEqual(390);
  for (const format of ["CSV", "JSON"]) {
    const [file] = await Promise.all([
      page.waitForEvent("download"),
      page
        .getByRole("link", { name: "Download quality report as " + format })
        .click(),
    ]);
    expect(await file.failure()).toBeNull();
    expect(file.suggestedFilename()).toContain(
      "-quality." + format.toLowerCase(),
    );
  }
});

test("show the automatic profiler separately from CPU calculations and switch backup platforms", async ({
  page,
}) => {
  await page.goto("/");
  const settings = await (await page.request.get("/api/v1/settings")).json();
  const profiler = "Profiler · " + settings.compute.device.toUpperCase();
  await page.getByRole("button", { name: profiler }).click();
  const backend = page
    .locator("article")
    .filter({ has: page.getByRole("heading", { name: "Compute backend" }) });
  await expect(backend).toContainText(profiler);
  await expect(backend).toContainText("float64");
  if (settings.compute.fallback_reason)
    await expect(backend).toContainText(settings.compute.fallback_reason);
  const saveRequest = page.waitForRequest(
    (req) => req.url().endsWith("/settings") && req.method() === "POST",
  );
  await page.getByRole("button", { name: "Save settings" }).click();
  expect((await saveRequest).postDataJSON()).not.toHaveProperty("compute");
  await expect(page.getByText("Saved", { exact: true })).toBeVisible();
  await page.setViewportSize({ width: 390, height: 844 });
  await page.getByText("Backup and restore commands").click();
  const guide = page.locator(".backup-guide");
  await expect(guide).toContainText(
    ".venv/bin/python -m myobench.maintenance backup",
  );
  await page.getByLabel("Terminal").selectOption("windows");
  await expect(guide).toContainText(
    ".venv\\Scripts\\python.exe -m myobench.maintenance restore",
  );
  expect(
    await page.evaluate(() => document.documentElement.scrollWidth),
  ).toBeLessThanOrEqual(390);
  await page.getByRole("button", { name: "Open exports" }).click();
  await expect(
    page.getByRole("heading", { name: "Export options" }),
  ).toBeVisible();
});

test("natural history reports withhold unsupported intervals on mobile", async ({
  page,
}) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/");
  await page
    .getByRole("button", { name: /Open LGMD R5 · Respiratory assessment/ })
    .click();
  const check = page.getByLabel(/Assume independent participants/);
  const study = page.getByLabel("Published study", { exact: true });
  await expect(page.getByRole("group", { name: /FVC · mean/ })).toContainText(
    "No CI",
  );
  await expect(check).toHaveCount(0);
  await expect(study).toHaveValue("sgcg-fvc");
  await study.selectOption("dysf-fvc");
  await check.check();
  await expect(page.getByRole("group", { name: /FVC · mean/ })).toContainText(
    "estimated CI",
  );
  await study.selectOption("ano5-ck");
  await expect(check).toHaveCount(0);
  await expect(
    page.getByRole("group", { name: /Serum CK · mean/ }),
  ).toContainText("No CI");
  expect(
    await page.evaluate(() => document.documentElement.scrollWidth),
  ).toBeLessThanOrEqual(390);
});

test("try the bundled CSV, rename a column and audit fixed pairs", async ({
  page,
}) => {
  await page.goto("/");
  await page.getByRole("button", { name: "Import dataset" }).click();
  const download = page.waitForEvent("download");
  await page.getByRole("link", { name: "Download CSV" }).click();
  expect((await download).suggestedFilename()).toMatch(/grid-counts\.csv$/);
  await page.getByRole("button", { name: "Try sample dataset" }).click();
  await expect(page.getByLabel("Metric", { exact: true })).toHaveValue(
    "observed",
  );
  await page.getByLabel("Column observed", { exact: true }).fill("counted");
  await page
    .getByRole("button", { name: "Import sample & view charts" })
    .click();
  await expect(page.getByLabel("Distribution plot").first()).toBeVisible();
  await expect(page.getByLabel("counted", { exact: true })).toBeChecked();
  await page
    .getByRole("button", { name: "Compare observed and predicted" })
    .click();
  await page.getByRole("button", { name: "Calculate agreement" }).click();
  await expect(
    page.getByRole("heading", { name: "Agreement results" }),
  ).toBeVisible();
  await expect(page.getByText("12 / 12", { exact: true })).toBeVisible();
  await page.getByLabel("Display", { exact: true }).selectOption("predicted");
  await expect(
    page.getByRole("figure", { name: "Paired observations" }),
  ).toBeVisible();
  await page.setViewportSize({ width: 390, height: 844 });
  const chart = page
    .getByRole("figure", { name: "Paired observations" })
    .locator(".plot svg.recharts-surface");
  await expect(chart).toBeVisible();
  await expect
    .poll(() => chart.evaluate((el) => el.getBoundingClientRect().right))
    .toBeLessThanOrEqual(390);
  expect(
    await page.evaluate(() => document.documentElement.scrollWidth),
  ).toBeLessThanOrEqual(390);
});

test("phenotype series retain shared totals and never offer mean intervals", async ({
  page,
}) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/");
  await page
    .getByRole("button", { name: /Open LGMD R5 · Respiratory assessment/ })
    .click();
  const study = page.getByLabel("Published study", { exact: true });
  for (const [id, value] of [
    ["col6a1-phenotypes", "17 of 64"],
    ["col6a2-phenotypes", "9 of 18"],
    ["col6a3-phenotypes", "6 of 21"],
  ]) {
    await study.selectOption(id);
    await expect(page.getByText(value, { exact: true })).toBeVisible();
    await expect(page.locator("meter")).toHaveCount(3);
    await expect(
      page.getByLabel(/Assume independent participants/),
    ).toHaveCount(0);
    expect(
      await page.evaluate(() => document.documentElement.scrollWidth),
    ).toBeLessThanOrEqual(390);
  }
  await study.selectOption("sgca-ck");
  await expect(
    page.getByRole("group", { name: /Serum CK · mean/ }),
  ).toContainText("No CI");
});

test("switching from the demo to a local file clears attribution and review", async ({
  page,
}) => {
  await page.goto("/");
  await page.getByRole("button", { name: "Import dataset" }).click();
  await page.getByRole("button", { name: "Try sample dataset" }).click();
  await expect(
    page.getByRole("button", { name: "Import sample & view charts" }),
  ).toBeVisible();
  await page.locator("input[type=file]").setInputFiles({
    name: "switch.csv",
    mimeType: "text/csv",
    buffer: Buffer.from("x,y\n1,2\n3,4\n"),
  });
  await expect(page.getByLabel("Dataset name")).toHaveValue("switch");
  await expect(page.getByLabel("Source URL or identifier")).toHaveValue("");
  await expect(page.getByLabel("License")).toHaveValue("");
  await expect(page.getByLabel("Metric", { exact: true })).toHaveValue("");
  await expect(page.getByLabel(/I checked reuse/)).not.toBeChecked();
  await expect(
    page.getByRole("button", { name: "Import sample & view charts" }),
  ).toHaveCount(0);
});
