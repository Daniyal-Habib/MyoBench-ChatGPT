import { describe, it, expect } from "vitest";
import { fmt, pct, day } from "../app/lib";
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
