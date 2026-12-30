"use client";
import { Download } from "lucide-react";
import {
  Box,
  Facts,
  Notes,
  Raw,
  Table,
  pct,
  base,
  type Dataset,
  type Quality,
} from "../lib";
import { presets } from "../datasetMapping";

interface Props {
  dataset: Dataset;
  quality: Quality;
  expanded: boolean;
}

export function DataQuality({ dataset, quality, expanded }: Props) {
  const path =
    base +
    "datasets/" +
    encodeURIComponent(dataset.id) +
    "/quality/export?format=";
  const roles = quality.roles ?? dataset.roles;
  const preset = quality.preset ?? dataset.preset ?? "custom";
  return (
    <Box
      title="Data quality"
      tools={
        <div className="actions">
          <span className="badge good">
            {pct(quality.completeness)} complete
          </span>
          {["csv", "json"].map((format) => (
            <a
              key={format}
              className="btn"
              href={path + format}
              download
              aria-label={"Download quality report as " + format.toUpperCase()}
            >
              <Download />
              {format.toUpperCase()}
            </a>
          ))}
        </div>
      }
    >
      <Facts
        data={{
          rows: quality.row_count,
          columns: quality.column_count,
          missing: quality.missing,
          duplicates: quality.duplicates,
        }}
      />
      {roles && Object.keys(roles).length > 0 && (
        <>
          <h2>Column roles · {presets[preset]}</h2>
          <Facts data={roles} />
        </>
      )}
      <Notes items={quality.warnings} />
      {expanded && (
        <Table
          rows={Object.entries(quality.columns).map(([column, details]) => ({
            column,
            ...details,
          }))}
        />
      )}
      <Raw title="Column diagnostics" data={quality} />
    </Box>
  );
}
