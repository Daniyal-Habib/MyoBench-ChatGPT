"use client";
import { useState } from "react";
import {
  Box,
  Empty,
  ErrorBox,
  ExportJSON,
  SaveRun,
  Select,
  Table,
  Waiting,
  useApp,
  useData,
} from "../lib";
import { Frontier } from "../diagnostics";
import { StudySelection } from "./StudySelection";

interface Pareto {
  cards: { id: string; [k: string]: string | number | null }[];
  frontier: string[];
  excluded: string[];
  dominated_by: Record<string, string[]>;
}
const dims = [
  "completeness",
  "uncertainty_coverage",
  "reproducibility",
  "source_completeness",
  "evidence_coverage",
  "rounding_mae_pp",
  "brier",
  "ece",
];
export function ParetoView() {
  const { studies: all, inspect, page } = useApp();
  const studies = all.filter((s) => s.kind !== "clinical");
  const [ids, select] = useState(() => studies.slice(0, 24).map((s) => s.id));
  const [x, axisX] = useState(dims[0]),
    [y, axisY] = useState(dims[1]),
    [dx, setX] = useState("max"),
    [dy, setY] = useState("max"),
    [tolerance, tol] = useState(0);
  const params = {
    report_ids: ids,
    dimensions: [x, y],
    directions: { [x]: dx, [y]: dy },
    tolerance,
  };
  const valid = ids.length > 1 && x !== y;
  const q = useData<Pareto>("benchmarks/pareto", params, valid);
  const r = q.data;
  return (
    <>
      <Box
        title="Study selection"
        tools={
          r && (
            <div className="actions">
              <ExportJSON data={r} />
              <SaveRun
                kind="pareto"
                params={params}
                name={page + " · " + ids.join(", ")}
              />
            </div>
          )
        }
      >
        <StudySelection studies={studies} ids={ids} select={select} />
        <div className="fields">
          <Select label="X axis" value={x} options={dims} onChange={axisX} />
          <Select
            label="X direction"
            value={dx}
            options={["max", "min"]}
            onChange={setX}
          />
          <Select label="Y axis" value={y} options={dims} onChange={axisY} />
          <Select
            label="Y direction"
            value={dy}
            options={["max", "min"]}
            onChange={setY}
          />
          <label>
            Tolerance
            <input
              type="number"
              min={0}
              step="any"
              value={tolerance}
              onChange={(e) => tol(+e.target.value)}
            />
          </label>
        </div>
        {!valid ? (
          <Empty>Select at least two studies and distinct objectives.</Empty>
        ) : q.isPending ? (
          <Waiting />
        ) : (
          <ErrorBox error={q.error} />
        )}
      </Box>
      {r && (
        <Box title="Pareto frontier">
          <p>
            Each frontier record has no competitor at least as good on both axes
            with an improvement beyond tolerance. Labels inside the points count
            coincident records. Select a point to inspect them together.
          </p>
          <Frontier data={r} x={x} y={y} />
          <Table
            rows={r.cards.map((c) => ({
              id: c.id,
              [x]: c[x],
              [y]: c[y],
              status: r.frontier.includes(c.id)
                ? "Frontier"
                : r.excluded.includes(c.id)
                  ? "Excluded"
                  : "Dominated",
              dominated_by: r.dominated_by[c.id]?.join(", "),
            }))}
            inspect={(v) => inspect("Reporting objectives", v)}
          />
        </Box>
      )}
    </>
  );
}
