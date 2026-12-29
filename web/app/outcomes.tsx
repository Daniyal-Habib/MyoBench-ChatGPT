"use client";
import { useState } from "react";
import {
  Box,
  Table,
  Notes,
  Raw,
  Source,
  Facts,
  Select,
  ErrorBox,
  Waiting,
  SaveRun,
  ExportJSON,
  useApp,
  useData,
  pct,
  fmt,
  type Study,
} from "./lib";
import { Figure, Plot, palette } from "./charts";
import { Frontier } from "./diagnostics";

type Bounds = [number, number];
type Observation = {
  label: string;
  group: string;
  visit: string;
  category: string;
  statistic: string;
  estimate: number;
  unit: string;
  n: number | null;
  sd: number | null;
  locator: string;
  measure: string;
  reported_ci: Bounds | null;
  calculated_ci: Bounds | null;
  level: number | null;
  calculated_level: number | null;
  warnings: string[];
  reported_width: number | null;
};
export interface ClinicalBenchmark {
  kind: "clinical";
  id: string;
  source: Study;
  summary: Record<string, number>;
  rows: Observation[];
  warnings: string[];
  formula: string;
}

function ClinicalChart({ rows, study }: { rows: Observation[]; study: Study }) {
  const { inspect, settings } = useApp();
  const first = rows[0];
  const domain = rows.flatMap((r) => [
    r.estimate,
    ...(r.reported_ci ?? []),
    ...(r.calculated_ci ?? []),
  ]);
  const low = Math.min(0, ...domain),
    high = Math.max(0, ...domain);
  const x = (n: number) => 215 + ((n - low) / (high - low || 1)) * 350;
  const height = rows.length * 47 + 63;
  const title = first.label + " · " + first.statistic + " (" + first.unit + ")";
  return (
    <Figure title={title} source={study.title + " · " + first.locator}>
      <div className="scroll">
        <svg
          width="100%"
          style={{ minWidth: 665 }}
          viewBox={"0 0 685 " + height}
          role="group"
          aria-label={title}
        >
          <line
            x1={x(0)}
            x2={x(0)}
            y1={8}
            y2={height - 55}
            stroke="currentColor"
            opacity=".27"
            strokeDasharray="3 4"
          />
          {rows.map((r, i) => {
            const y = 24 + 47 * i;
            const bounds = r.reported_ci ?? r.calculated_ci;
            const color = r.calculated_ci ? palette[1] : palette[0];
            const desc =
              r.group +
              " · " +
              r.visit +
              " · " +
              fmt(r.estimate, settings.precision) +
              " " +
              r.unit +
              (bounds
                ? " · " +
                  pct(r.level ?? r.calculated_level) +
                  " CI " +
                  bounds.map((v) => fmt(v)).join(" to ")
                : " · No CI");
            const open = () =>
              inspect(desc, {
                row: r,
                source: study.source,
                publication: study.source_meta,
              });
            return (
              <g
                key={i}
                tabIndex={0}
                role="button"
                aria-label={desc}
                style={{ cursor: "pointer" }}
                onClick={open}
                onKeyDown={(e) => {
                  if (e.key === "Enter" || e.key === " ") {
                    e.preventDefault();
                    open();
                  }
                }}
              >
                <title>{desc}</title>
                <rect
                  x={0}
                  y={y - 20}
                  width={685}
                  height={42}
                  rx={4}
                  fill="currentColor"
                  opacity={i % 2 ? 0.035 : 0}
                />
                <text x={5} y={y - 2} fontSize={12} fill="currentColor">
                  {r.group} · {r.visit}
                </text>
                <text
                  x={5}
                  y={y + 13}
                  fontSize={11}
                  fill="currentColor"
                  opacity={0.75}
                >
                  n = {fmt(r.n)} ·{" "}
                  {bounds
                    ? pct(r.level ?? r.calculated_level) +
                      (r.reported_ci ? " published CI" : " estimated CI")
                    : "No CI"}
                </text>
                {bounds && (
                  <g stroke={color} strokeWidth={2}>
                    <line x1={x(bounds[0])} x2={x(bounds[1])} y1={y} y2={y} />
                    {bounds.map((v, j) => (
                      <line key={j} x1={x(v)} x2={x(v)} y1={y - 5} y2={y + 5} />
                    ))}
                  </g>
                )}
                <circle cx={x(r.estimate)} cy={y} r={5} fill={color} />
                <text
                  x={677}
                  textAnchor="end"
                  y={y + 4}
                  fontSize={13}
                  fill="currentColor"
                >
                  {fmt(r.estimate, settings.precision)}
                </text>
              </g>
            );
          })}
          <line
            x1={215}
            x2={565}
            y1={height - 47}
            y2={height - 47}
            stroke="currentColor"
            opacity=".35"
          />
          {(high === low ? [0] : [0, 0.25, 0.5, 0.75, 1]).map((f) => {
            const v = low + f * (high - low);
            return (
              <text
                x={x(v)}
                y={height - 30}
                key={f}
                textAnchor="middle"
                fontSize={11}
                fill="currentColor"
              >
                {fmt(v)}
              </text>
            );
          })}
          <text
            x={390}
            y={height - 7}
            fontSize={12}
            textAnchor="middle"
            fill="currentColor"
          >
            {title}
          </text>
        </svg>
      </div>
    </Figure>
  );
}

export function ClinicalPanel({
  result: r,
  selected,
  setLabel,
}: {
  result: ClinicalBenchmark;
  selected?: string;
  setLabel: (label: string) => void;
}) {
  const { inspect } = useApp();
  const names = Array.from(new Set(r.rows.map((v) => v.label)));
  const label = selected && names.includes(selected) ? selected : names[0];
  const rows = r.rows.filter((v) => v.label === label);
  const show = (bounds: Bounds | null, level: number | null) =>
    bounds
      ? pct(level) + " · " + bounds.map((x) => fmt(x, 4)).join(" to ")
      : null;
  return (
    <Box
      title={r.source.title}
      tools={<Source text="Publication" href={r.source.source} />}
    >
      <p>
        {r.source.cohort} · {r.source.time}
      </p>
      <Facts
        data={{
          summaries: r.summary.rows,
          printed_SD: r.summary.reported_sd,
          published_CI: r.summary.reported_intervals,
          estimated_CI: r.summary.calculated_intervals,
          missing_n: r.summary.missing_n,
        }}
      />
      <Select
        label="Clinical endpoint"
        options={names}
        value={label}
        onChange={setLabel}
      />
      <p>
        <span className="badge">{rows[0].category}</span> {rows[0].measure} ·{" "}
        {rows[0].unit}
      </p>
      <ClinicalChart rows={rows} study={r.source} />
      <Table
        rows={rows.map((v) => ({
          group: v.group,
          visit: v.visit,
          n: v.n,
          [v.statistic]: v.estimate,
          unit: v.unit,
          printed_SD: v.sd,
          published_CI: show(v.reported_ci, v.level),
          estimated_CI: show(v.calculated_ci, v.calculated_level),
          published_CI_width: v.reported_width,
        }))}
        inspect={(row) =>
          inspect(label, {
            row: rows.find(
              (x) => x.visit === row.visit && x.group === row.group,
            ),
            method: r.formula,
            source: r.source.source,
            publication: r.source.source_meta,
          })
        }
      />
      <small>
        Dots show published estimates. Whiskers show confidence limits when
        available. A dash means unavailable. Saving includes every endpoint.
      </small>
      <Notes
        items={Array.from(
          new Set([...rows.flatMap((x) => x.warnings), ...r.warnings]),
        )}
      />
      <Raw title="All clinical summaries, calculations and sources" data={r} />
    </Box>
  );
}

type PublicCard = {
  id: string;
  records: number;
  publications: number;
  largest_share: number;
  remaining_min: number | null;
  remaining_max: number | null;
  [key: string]: string | number | null;
};
interface Coverage {
  cards: PublicCard[];
  papers: number;
  source: { records: number; unattributed: number; citation: string };
  undated_records: number;
  attributed: number;
  dated_records: number;
  warnings: string[];
  frontier: string[];
  excluded: string[];
  dominated_by: Record<string, string[]>;
  method: string;
}
export function PublicPanel({ front }: { front: boolean }) {
  const { go, inspect } = useApp();
  const [x, setX] = useState("publications");
  const params = {
    report_ids: ["lnpdb-coverage"],
    dimensions: [x, "largest_share"],
  };
  const q = useData<Coverage>("benchmarks/pareto", params);
  const d = q.data;
  if (!d) return q.error ? <ErrorBox error={q.error} /> : <Waiting />;
  return (
    <Box
      title="LNPDB · Publication coverage"
      tools={
        <div className="actions">
          <ExportJSON data={d} />
          <SaveRun
            kind="pareto"
            params={params}
            name="LNPDB · Publication coverage"
          />
        </div>
      }
    >
      <div className="actions">
        <Source text="Original publication" href={d.source.citation} />
        <button
          className="link"
          onClick={() => go("Datasets", "lnpdb-coverage")}
        >
          Inspect publication counts
        </button>
        <button
          className="link"
          onClick={() => go("Statistical Analysis", "lnpdb-coverage")}
        >
          Analyze counts
        </button>
      </div>
      <Facts
        data={{
          CSV_rows: d.source.records,
          with_PMID: d.attributed,
          without_PMID: d.source.unattributed,
          PMIDs: d.papers,
          undated_rows: d.undated_records,
          dated_rows: d.dated_records,
        }}
      />
      {front ? (
        <>
          <Select
            label="Maximize coverage"
            options={["publications", "records"]}
            value={x}
            onChange={setX}
          />
          <p>
            Each point represents a publication year. Prefer more {x} and a
            smaller share attributable to a single paper. A year on the frontier
            reflects the distribution of citations only.
          </p>
          <Frontier key={x} data={d} x={x} y="largest_share" />
        </>
      ) : (
        <>
          <h2>Leave one publication out</h2>
          <p>
            How many database records would remain in each publication year if
            one contributing paper were omitted?
          </p>
          <Plot
            title="Records by publication year"
            type="bar"
            x="Year with records"
            y="CSV rows"
            data={d.cards.map((v) => ({ x: v.id, y: v.records, name: v.id }))}
            source="LNPDB · dated citation groups"
          />
        </>
      )}
      <p>{d.method}</p>
      <Table
        rows={d.cards.map((c) => ({
          year: c.id,
          publications: c.publications,
          records: c.records,
          largest_share: pct(c.largest_share),
          remaining_min: c.remaining_min,
          remaining_max: c.remaining_max,
          ...(front
            ? { status: d.frontier.includes(c.id) ? "Frontier" : "Dominated" }
            : {}),
        }))}
        inspect={(row) =>
          inspect("Annual coverage", {
            year: d.cards.find((v) => v.id === row.year),
            source: d.source,
            method: d.method,
          })
        }
      />
      <Notes items={d.warnings} />
      <Raw title="Projection, attribution and sensitivity" data={d} />
    </Box>
  );
}
