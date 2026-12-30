"use client";
import { useState } from "react";
import {
  Box,
  ErrorBox,
  ExportJSON,
  Facts,
  Notes,
  Raw,
  SaveRun,
  Select,
  Source,
  Table,
  Waiting,
  pct,
  useApp,
  useData,
} from "../lib";
import { Frontier } from "../diagnostics";
import { Plot } from "../charts";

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
export function PublicCoverage({ front }: { front: boolean }) {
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
