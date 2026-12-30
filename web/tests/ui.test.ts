import { describe, it, expect } from "vitest";
import { fmt, pct, day } from "../app/lib";
import { mappedRoles, suggestRoles } from "../app/datasetMapping";

describe("Numerical presentation", () => {
  it("keeps missing values distinct from zero", () => {
    expect(fmt(null)).toBe("—");
    expect(pct(undefined)).toBe("—");
    expect(pct(0)).toBe("0%");
  });
  it("rounds for display only", () => {
    expect(fmt(5 / 6, 4)).toBe("0.8333");
    expect(pct(5 / 6)).toBe("83.3%");
  });
  it("shows a readable date", () =>
    expect(day("2020-03-04T12:00:00")).toContain("2020"));
});

describe("Column mapping", () => {
  const types = {
    raw: "number",
    n: "number",
    year: "number",
    cohort: "text",
    unit: "text",
    a: "number",
    b: "number",
    events: "number",
  };
  const mapping = {
    raw: "Estimate",
    n: "Sample size",
    year: "Year",
    cohort: "Group",
    unit: "Units",
    a: "CI-low",
    b: "CI high",
    events: "Events",
  };
  it("leaves custom imports unassigned", () => {
    expect(suggestRoles("custom", mapping, types)).toEqual({});
    expect(mappedRoles({ metric: "", year: "year" }, mapping)).toEqual({
      year: "Year",
    });
  });
  it("suggests only type-compatible columns for interval summaries", () => {
    expect(
      suggestRoles("estimate_ci", mapping, { ...types, n: "text" }),
    ).toEqual({
      metric: "raw",
      lower: "a",
      upper: "b",
      group: "cohort",
      unit: "unit",
    });
  });
  it("prefers event counts over estimates for the counts preset", () => {
    const roles = suggestRoles("counts", mapping, types);
    expect(roles.metric).toBe("events");
    expect(roles.denominator).toBe("n");
    expect(roles.lower).toBeUndefined();
  });
  it("sends final names after editing a longitudinal suggestion", () => {
    const roles = suggestRoles("longitudinal", mapping, types);
    const edited = { ...roles, group: "", metric: "events" };
    expect(
      mappedRoles(edited, { ...mapping, events: "Recorded count" }),
    ).toEqual({
      metric: "Recorded count",
      lower: "CI-low",
      upper: "CI high",
      denominator: "Sample size",
      unit: "Units",
      year: "Year",
    });
  });
  it("does not guess between ambiguous headers", () => {
    const headers = { a: "CI low", b: "ci_low" };
    expect(suggestRoles("estimate_ci", headers, types)).toEqual({});
  });
});
