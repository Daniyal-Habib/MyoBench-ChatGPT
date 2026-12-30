"use client";
import { DatasetPicker } from "./DatasetPicker";
import { useState } from "react";
import { useMutation } from "@tanstack/react-query";
import { Play } from "lucide-react";
import {
  Box,
  Empty,
  ErrorBox,
  ExportJSON,
  Facts,
  Level,
  Notes,
  Raw,
  SaveRun,
  Select,
  Source,
  Table,
  Waiting,
  request,
  useApp,
} from "../lib";
import { Correlations } from "../diagnostics";
import { Distribution, type Results } from "./Distribution";

const methods = {
  summary: ["auto"],
  confidence: ["t", "normal", "bootstrap", "wilson"],
  correlation: ["pearson", "spearman", "kendall"],
  test: [
    "student",
    "welch",
    "paired",
    "mannwhitney",
    "wilcoxon",
    "anova",
    "kruskal",
    "chi2",
    "fisher",
    "shapiro",
    "levene",
    "ks",
  ],
};
type Kind = keyof typeof methods;
export function StatisticalAnalysis() {
  const { datasets, id, settings, go, inspect } = useApp(),
    d =
      datasets.find((x) => x.id === id) ||
      datasets.find((x) => x.id === "protein-properties") ||
      datasets[0];
  const [kind, set] = useState<Kind>("summary"),
    [method, choose] = useState("auto"),
    [columns, select] = useState(
      d?.id === "lnpdb-coverage"
        ? ["records"]
        : (d?.numeric_columns.slice(0, 1) ?? []),
    ),
    [group, groupBy] = useState(""),
    [missing, policy] = useState("omit"),
    [level, confidence] = useState(settings.level),
    [independent, confirm] = useState(false),
    [correction, correct] = useState("holm");
  const aggregate = method === "wilson" && columns.length === 2;
  const params = {
    dataset_id: d?.id,
    method,
    columns:
      aggregate && columns.includes("events") && columns.includes("n")
        ? ["events", "n"]
        : columns,
    group: group || null,
    level,
    missing,
    independent: !aggregate && independent,
    correction,
    seed: 42,
  };
  const run = useMutation({
    mutationFn: (p: typeof params) => request<Results>("statistics/" + kind, p),
  });
  if (!d) return <Empty>Import data to begin.</Empty>;
  const result =
    JSON.stringify(run.variables) === JSON.stringify(params) ? run.data : null;
  return (
    <>
      <Box title="Configure analysis" tools={<Source href={d.source} />}>
        <form
          className="stack"
          onSubmit={(e) => {
            e.preventDefault();
            run.mutate(params);
          }}
        >
          <div className="fields">
            <DatasetPicker
              d={d}
              options={datasets.filter(
                (r) => r.category !== "Clinical summaries",
              )}
              onChange={(v) => go("Statistical Analysis", v)}
            />
            <Select
              label="Analysis"
              options={[
                ["summary", "Descriptive statistics"],
                ...(d.id === "lnpdb-coverage"
                  ? []
                  : [
                      ["confidence", "Confidence intervals"] as [
                        string,
                        string,
                      ],
                    ]),
                ["correlation", "Correlation"],
                ...(d.id === "lnpdb-coverage"
                  ? []
                  : [["test", "Statistical test"] as [string, string]]),
              ]}
              value={kind}
              onChange={(v) => {
                set(v as Kind);
                choose(methods[v as Kind][0]);
                groupBy("");
                run.reset();
              }}
            />
          </div>
          <label>Numeric columns · {d.row_count} rows</label>
          <div className="actions">
            {d.numeric_columns.map((c) => (
              <label key={c} className="check">
                <input
                  checked={columns.includes(c)}
                  type="checkbox"
                  onChange={(e) =>
                    select(
                      e.target.checked
                        ? [...columns, c]
                        : columns.filter((x) => x !== c),
                    )
                  }
                />
                {c}
              </label>
            ))}
          </div>
          <div className="fields">
            <Select
              label="Method"
              options={methods[kind]}
              value={method}
              onChange={(v) => {
                choose(v);
                if (
                  v === "wilson" &&
                  d.numeric_columns.includes("events") &&
                  d.numeric_columns.includes("n")
                ) {
                  select(["events", "n"]);
                  confirm(false);
                }
              }}
            />
            <Select
              label="Missing values"
              options={[
                ["omit", "Omit missing values"],
                ["raise", "Stop on missing values"],
              ]}
              value={missing}
              onChange={policy}
            />
            {kind !== "summary" && (
              <Level value={level} onChange={confidence} />
            )}
            {kind === "test" && (
              <Select
                label="Grouping variable"
                options={[["", "No grouping"], ...d.columns]}
                value={group}
                onChange={groupBy}
              />
            )}
            {kind === "correlation" && (
              <Select
                label="Correction"
                options={["holm", "bonferroni", "fdr_bh"]}
                value={correction}
                onChange={correct}
              />
            )}
          </div>
          {!aggregate && d.id !== "lnpdb-coverage" && (
            <label className="check">
              <input
                type="checkbox"
                checked={independent}
                onChange={(e) => confirm(e.target.checked)}
              />
              I have verified independence of sampling units. Overlapping
              endpoints do not qualify.
            </label>
          )}
          {method === "wilson" && (
            <small>
              Select events followed by n for aggregate counts, or one binary
              column.
            </small>
          )}
          <button
            className="primary"
            disabled={!columns.length || run.isPending}
          >
            <Play />
            Run analysis
          </button>
        </form>
        <ErrorBox error={run.error} />
      </Box>
      {run.isPending && <Waiting />}
      {result && (
        <>
          <Box
            title="Analysis results"
            tools={
              <div className="actions">
                <ExportJSON data={result} />
                <SaveRun
                  kind={kind}
                  params={params}
                  name={d.name + " · " + kind}
                />
              </div>
            }
          >
            <Notes items={result.warnings} />
            {result.assumptions?.map((s) => (
              <p key={s}>{s}</p>
            ))}
            {result.intervals && (
              <Table
                rows={result.intervals}
                inspect={(row) =>
                  inspect("Interval", { row, params, dataset: d })
                }
              />
            )}
            {result.pairs && (
              <Correlations pairs={result.pairs} source={d.name} />
            )}{" "}
            {result.pairs && (
              <Table
                rows={result.pairs}
                inspect={(row) => inspect("Pair", { row, params, dataset: d })}
              />
            )}
            {result.statistic != null && (
              <Facts
                data={{
                  statistic: result.statistic,
                  p: result.p,
                  effect: result.effect,
                  method: result.effect_method,
                }}
              />
            )}
            <Raw data={{ result, params, dataset: d }} />
          </Box>
          {Object.entries(result.columns || {}).map(([column, s]) => (
            <Distribution key={column} d={d} s={s} name={column} />
          ))}
        </>
      )}
    </>
  );
}
