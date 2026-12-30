"use client";
import { DatasetPicker } from "./DatasetPicker";
import { useState } from "react";
import {
  Box,
  Empty,
  ErrorBox,
  Facts,
  Notes,
  Raw,
  SaveRun,
  Source,
  Table,
  Waiting,
  base,
  fmt,
  type Rows,
  useApp,
  useData,
} from "../lib";
import { Figure, palette } from "../charts";

interface AuditResult {
  components: {
    label: string;
    value: number | null;
    unit: string;
    converted: number | null;
  }[];
  reported: number | null;
  recalculated: number | null;
  difference: number | null;
  relative_difference: number | null;
  unit: string;
  warnings: string[];
  source: string;
}
export function MeasurementAuditor() {
  const { datasets, id, go, inspect, settings } = useApp(),
    options = datasets.filter((x) =>
      ["label", "value", "unit", "reported_total"].every((k) =>
        x.columns.includes(k),
      ),
    ),
    d = options.find((x) => x.id === (id || "length-sgcb")) || options[0];
  const family = [
    "nm um mm cm m pm",
    "ng ug mg g kg pg",
    "Da kDa MDa",
    "nL uL mL L",
    "s ms min h",
    "mol mmol umol nmol",
    "percent dimensionless fraction %",
    "nt knt",
    "bp kbp kb",
    "aa kaa",
  ]
    .map((s) => s.split(" "))
    .find((u) => u.includes(d?.units.reported_total || d?.units.value));
  const [unit, set] = useState(
      family?.includes(settings.unit) ? settings.unit : "",
    ),
    params = { dataset_id: d?.id, unit: unit || null };
  const q = useData<AuditResult>("measurements/audit", params, !!d),
    r = q.data;
  const overview = useData<Rows>("datasets/transcript-audit/rows");
  if (!d)
    return (
      <Empty>
        Import published components with label, value, unit, reported_total and
        total_unit columns.
      </Empty>
    );
  let cursor = 0;
  return (
    <>
      <details>
        <summary>Compare published transcript lengths</summary>
        <Box
          title="Primary transcript audit"
          tools={
            <a
              className="btn"
              href={base + "datasets/transcript-audit/export?format=csv"}
            >
              CSV
            </a>
          }
        >
          <p>
            Inclusive exon spans checked against Ensembl annotations. Select any
            entry to inspect its source measurements. These lengths include
            untranslated regions.
          </p>
          {overview.data ? (
            <Table
              rows={overview.data.rows.map(
                ({
                  gene,
                  transcript,
                  exons,
                  reported_nt,
                  calculated_nt,
                  difference_nt,
                }) => ({
                  gene,
                  transcript,
                  exons,
                  reported_nt,
                  calculated_nt,
                  difference_nt,
                }),
              )}
              inspect={(row) => {
                set("");
                go(
                  "Measurement Auditor",
                  "length-" + String(row.gene).toLowerCase(),
                );
              }}
            />
          ) : overview.error ? (
            <ErrorBox error={overview.error} />
          ) : (
            <Waiting />
          )}
        </Box>
      </details>
      <Box title="Published measurements" tools={<Source href={d.source} />}>
        <div className="fields">
          <DatasetPicker
            d={d}
            options={options}
            onChange={(v) => go("Measurement Auditor", v)}
          />
          <label>
            Convert to
            <input
              placeholder="Original unit"
              value={unit}
              onChange={(e) => set(e.target.value)}
            />
          </label>
        </div>
        <ErrorBox error={q.error} />
      </Box>
      {q.isPending && <Waiting />}
      {r && (
        <>
          <Box
            title={"Length accounting · " + r.unit}
            tools={
              <SaveRun
                kind="audit"
                name={d.name + " · audit"}
                params={params}
              />
            }
          >
            <Facts
              data={{
                reported: r.reported,
                recalculated: r.recalculated,
                difference: r.difference,
                relative_difference: r.relative_difference,
              }}
            />
            <Notes items={r.warnings} />
            {!!r.recalculated && (
              <Figure
                title={"Components in " + r.unit}
                source={d.name + " · " + r.components.length + " components"}
              >
                <svg viewBox="0 0 800 55" width="100%">
                  {r.components.map((c, i) => {
                    const left = cursor;
                    cursor += (800 * (c.converted ?? 0)) / r.recalculated!;
                    return (
                      <rect
                        key={i}
                        x={left}
                        width={cursor - left}
                        y="7"
                        height="38"
                        fill={palette[i % palette.length]}
                        stroke="var(--panel)"
                        onClick={() =>
                          inspect(c.label, { component: c, dataset: d })
                        }
                      >
                        <title>
                          {c.label} · {fmt(c.converted)} {r.unit}
                        </title>
                      </rect>
                    );
                  })}
                </svg>
              </Figure>
            )}
            <Raw
              title="Calculation · sum of converted components minus reported total"
              data={{ result: r, params, source: d.source }}
            />
          </Box>
          <Box title="Component measurements">
            <Table
              rows={r.components}
              inspect={(row) => inspect(String(row.label), { row, dataset: d })}
            />
          </Box>
        </>
      )}
    </>
  );
}
