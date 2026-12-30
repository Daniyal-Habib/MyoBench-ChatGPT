"use client";
import {
  presets,
  roles,
  roleLabels,
  suggestRoles,
  type ColumnRoles,
  type MappingPreset,
} from "../datasetMapping";

interface Props {
  mapping: Record<string, string>;
  types: Record<string, string>;
  preset: MappingPreset;
  assigned: ColumnRoles;
  onChange: (preset: MappingPreset, assigned: ColumnRoles) => void;
}

export function ColumnRolesEditor({
  mapping,
  types,
  preset,
  assigned,
  onChange,
}: Props) {
  const assignedColumns = new Set(Object.values(assigned));
  return (
    <fieldset className="role-editor">
      <legend>Column roles</legend>
      <p>
        Roles are optional. A preset suggests matches from column names and
        types. Review them before importing, or choose Custom to clear them.
      </p>
      <div className="role-fields">
        <label>
          Mapping preset
          <select
            aria-label="Mapping preset"
            value={preset}
            onChange={(event) => {
              const next = event.target.value as MappingPreset;
              onChange(next, suggestRoles(next, mapping, types));
            }}
          >
            {Object.entries(presets).map(([key, name]) => (
              <option key={key} value={key}>
                {name}
              </option>
            ))}
          </select>
        </label>
        {roles.map((role) => (
          <label key={role}>
            {roleLabels[role]}
            <select
              aria-label={roleLabels[role]}
              value={assigned[role] ?? ""}
              onChange={(event) =>
                onChange(preset, { ...assigned, [role]: event.target.value })
              }
            >
              <option value="">Unassigned</option>
              {Object.entries(mapping).map(([source, name]) => (
                <option
                  key={source}
                  value={source}
                  disabled={
                    assigned[role] !== source && assignedColumns.has(source)
                  }
                >
                  {name || source}
                </option>
              ))}
            </select>
          </label>
        ))}
      </div>
      <small>
        Use a separate column for each role. Denominators must be positive whole
        numbers. Enter years as whole numbers from 1 to 9999.
        {preset === "counts" &&
          " Use an integer event count between zero and the denominator for the metric."}
      </small>
    </fieldset>
  );
}
