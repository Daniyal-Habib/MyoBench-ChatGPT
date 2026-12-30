"use client";
import { useState } from "react";
import {
  Box,
  Empty,
  ErrorBox,
  Notes,
  Select,
  Table,
  type Dataset,
  type Rows,
  useData,
} from "../lib";
import { Correlations } from "../diagnostics";
import { Plot } from "../charts";
import { Distribution, type Results } from "./Distribution";

export function MolecularProperties({ d }: { d: Dataset }) {
  const cols = d.numeric_columns;
  const [x, setX] = useState(cols[0]),
    [y, setY] = useState(cols[1] || cols[0]);
  const rows = useData<Rows>("datasets/" + d.id + "/rows?limit=500"),
    summary = useData<Results>(
      "statistics/summary",
      { dataset_id: d.id, columns: [x] },
      !!x,
    ),
    corr = useData<Results>(
      "statistics/correlation",
      { dataset_id: d.id, columns: cols.slice(0, 12), method: "pearson" },
      cols.length > 1,
    );
  if (!cols.length)
    return <Empty>Choose a table with numeric descriptors.</Empty>;
  return (
    <>
      <Box title="Descriptor comparison">
        <div className="fields">
          <Select label="X axis" options={cols} value={x} onChange={setX} />
          <Select label="Y axis" options={cols} value={y} onChange={setY} />
        </div>
        <Plot
          x={x + " " + (d.units[x] || "")}
          y={y + " " + (d.units[y] || "")}
          source={d.name + " · first 500 rows · complete pairs"}
          title="Property pairs"
          data={(rows.data?.rows || [])
            .filter((r) => r[x] != null && r[y] != null)
            .map((r) => ({
              x: Number(r[x]),
              y: Number(r[y]),
              name: String(r.symbol || r.id || ""),
            }))}
        />
        <ErrorBox error={rows.error} />
      </Box>
      {summary.data?.columns?.[x] && (
        <Distribution d={d} s={summary.data.columns[x]} name={x} />
      )}
      <ErrorBox error={summary.error || corr.error} />
      {corr.data?.pairs && (
        <Box title="Pairwise correlations">
          <Correlations pairs={corr.data.pairs} source={d.name} />
          <Notes items={corr.data.warnings} />
          <Table rows={corr.data.pairs} />
        </Box>
      )}
    </>
  );
}
