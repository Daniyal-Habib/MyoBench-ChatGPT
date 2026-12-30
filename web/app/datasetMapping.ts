export const presets = {
  custom: "Custom",
  estimate_ci: "Estimate and confidence interval",
  counts: "Counts and denominators",
  longitudinal: "Longitudinal observations",
} as const;
export type MappingPreset = keyof typeof presets;

export const roleLabels = {
  metric: "Metric",
  denominator: "Denominator",
  lower: "Lower bound",
  upper: "Upper bound",
  group: "Group",
  year: "Year",
  unit: "Unit column",
} as const;
export type ColumnRole = keyof typeof roleLabels;
export type ColumnRoles = Partial<Record<ColumnRole, string>>;
export const roles = Object.keys(roleLabels) as ColumnRole[];

const aliases: Record<ColumnRole, string[]> = {
  metric: ["estimate", "metric", "value", "mean", "score", "rate"],
  denominator: ["denominator", "n", "total", "sample_size", "participants"],
  lower: [
    "lower",
    "low",
    "lower_bound",
    "ci_lower",
    "lower_ci",
    "ci_low",
    "lcl",
  ],
  upper: [
    "upper",
    "high",
    "upper_bound",
    "ci_upper",
    "upper_ci",
    "ci_high",
    "ucl",
  ],
  group: ["group", "cohort", "arm", "category", "stratum"],
  year: ["year", "visit_year", "publication_year", "study_year"],
  unit: ["unit", "units", "scale"],
};
const presetRoles: Record<MappingPreset, ColumnRole[]> = {
  custom: [],
  estimate_ci: ["metric", "lower", "upper", "denominator", "group", "unit"],
  counts: ["metric", "denominator", "group", "year", "unit"],
  longitudinal: roles,
};

// Keep source keys stable during editing. A rename must follow its role,
// its type and its units, even if a user swaps two column names.
export function suggestRoles(
  preset: MappingPreset,
  mapping: Record<string, string>,
  types: Record<string, string>,
): ColumnRoles {
  const entries = Object.entries(mapping);
  const result: ColumnRoles = {};
  for (const role of presetRoles[preset]) {
    const names =
      role === "metric" && preset === "counts"
        ? ["events", "count", "counts", "numerator", "cases"]
        : aliases[role];
    for (const alias of names) {
      const matches = entries.filter(
        ([source, name]) =>
          name.toLowerCase().replace(/[\s-]+/g, "_") === alias &&
          (role === "group" ||
            types[source] === (role === "unit" ? "text" : "number")),
      );
      if (matches.length === 1) {
        result[role] = matches[0][0];
        break;
      }
    }
  }
  return result;
}

export function mappedRoles(
  assigned: ColumnRoles,
  mapping: Record<string, string>,
): ColumnRoles {
  const result: ColumnRoles = {};
  for (const role of roles) {
    const source = assigned[role];
    if (source) result[role] = mapping[source];
  }
  return result;
}
