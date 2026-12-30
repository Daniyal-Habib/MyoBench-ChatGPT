"use client";
import { useState } from "react";
import {
  ArrowRight,
  BookOpen,
  ChevronRight,
  Database,
  Dna,
  FlaskConical,
} from "lucide-react";
import {
  Box,
  Empty,
  ErrorBox,
  Waiting,
  day,
  pct,
  type Benchmark,
  useApp,
  useData,
} from "../lib";
import { Donut, Figure, Forest, palette } from "../charts";
import { StudyTable } from "./StudyTable";

export function Overview() {
  const { genes, datasets, experiments, studies, go, settings } = useApp();
  const [selected, set] = useState("sgcb-r4");
  const rates = studies.filter((s) => !s.kind);
  const result = useData<Benchmark>("benchmarks/reproduce", {
    report_id: selected,
    method: "wilson",
    level: settings.level,
  });
  const values = [...new Set(studies.map((s) => s.modality))].map((name) => ({
    name,
    value: studies.filter((s) => s.modality === name).length,
  }));
  const summary = useData<{ reports: Benchmark[] }>(
    "benchmarks/compare",
    { report_ids: rates.slice(0, 24).map((s) => s.id) },
    studies.length > 0,
  );
  const derived = summary.data?.reports ?? [];
  const imports = datasets.filter(
    (d) =>
      !studies.some((s) => s.id === d.id) &&
      !d.id.startsWith("length-") &&
      !["protein-properties", "lnpdb-coverage", "transcript-audit"].includes(
        d.id,
      ),
  );
  const cards = [
    ["Registered genes", genes.length, Dna, "Gene Explorer"],
    ["Datasets", datasets.length, Database, "Datasets"],
    ["Study extracts", studies.length, BookOpen, "Research Studies"],
    [
      "Completed analyses",
      experiments.filter((e) => e.status === "completed").length,
      FlaskConical,
      "Experiments",
    ],
  ] as const;
  return (
    <>
      <div className="metrics">
        {cards.map(([label, n, Icon, to], i) => (
          <button key={label} onClick={() => go(to)}>
            <span className={"tile t" + i}>
              <Icon />
            </span>
            <span>
              {label}
              <b>{n}</b>
            </span>
            <ChevronRight />
          </button>
        ))}
      </div>
      <section className="overview">
        <Box
          title="Endpoint uncertainty"
          tools={
            <select
              aria-label="Study for confidence intervals"
              value={selected}
              onChange={(e) => set(e.target.value)}
            >
              {rates.map((s) => (
                <option key={s.id} value={s.id}>
                  {s.title}
                </option>
              ))}
            </select>
          }
        >
          {result.data ? (
            <>
              <div className="line legend">
                <span>
                  <i className="whisker" />
                  Event rate & {pct(result.data.level)} CI
                </span>
                <small>
                  {result.data.source.method} · n ={" "}
                  {result.data.summary.n_median ?? "—"} (median)
                </small>
              </div>
              <Forest data={result.data} limit={6} />
            </>
          ) : result.error ? (
            <ErrorBox error={result.error} />
          ) : (
            <Waiting />
          )}
        </Box>
        <Box
          title="Extracts by modality"
          tools={
            <button
              className="icon"
              aria-label="See research studies"
              onClick={() => go("Research Studies")}
            >
              <ArrowRight />
            </button>
          }
        >
          <Figure title="Extracts by modality" source="Local study registry">
            <Donut values={values} />
            <div className="counts">
              {values.map((v, i) => (
                <button
                  key={v.name}
                  className="line plain"
                  onClick={() => go("Research Studies", v.name)}
                >
                  <span>
                    <i
                      className="dot"
                      style={{ background: palette[i % palette.length] }}
                    />
                    {v.name}
                  </span>
                  <b>{v.value}</b>
                  <small>{pct(v.value / studies.length)}</small>
                </button>
              ))}
            </div>
          </Figure>
        </Box>
      </section>
      <Box
        title="Study benchmarks"
        tools={
          <button className="link" onClick={() => go("Comparisons")}>
            Compare studies <ArrowRight />
          </button>
        }
      >
        <StudyTable studies={studies} derived={derived} />
      </Box>
      <Box title="Clinical outcomes and public data">
        <div className="actions">
          {studies
            .filter((s) => s.kind === "clinical")
            .map((s) => (
              <button key={s.id} onClick={() => go("Benchmarks", s.id)}>
                {s.title}
                <ChevronRight />
              </button>
            ))}
          <button onClick={() => go("Uncertainty", "lnpdb-coverage")}>
            LNPDB coverage
            <ChevronRight />
          </button>
        </div>
      </Box>
      <div className="split">
        <Box title="Recent experiments">
          {experiments.length ? (
            experiments.slice(0, 5).map((e) => (
              <button
                key={e.id}
                className="plain line row"
                onClick={() => go("Experiments", e.id)}
              >
                {e.name}
                <small>
                  {e.status} · {day(e.updated)}
                </small>
              </button>
            ))
          ) : (
            <Empty>
              No experiments yet.{" "}
              <button
                className="link"
                onClick={() => go("Statistical Analysis")}
              >
                Create analysis
              </button>
            </Empty>
          )}
        </Box>
        <Box title="Recent imports">
          {imports.length ? (
            imports.slice(0, 5).map((d) => (
              <button
                key={d.id}
                className="plain line row"
                onClick={() => go("Datasets", d.id)}
              >
                {d.name}
                <small>{day(d.created)}</small>
              </button>
            ))
          ) : (
            <Empty>
              No files imported. Reference data is ready to explore.
            </Empty>
          )}
        </Box>
      </div>
      {derived.length > 0 && (
        <p className="caption">
          {derived.reduce((a, b) => a + b.summary.matches, 0)} percentages
          reproduced at published precision ·{" "}
          {derived.reduce((a, b) => a + b.warnings.length, 0)} study warnings ·{" "}
          {new Set(studies.map((s) => s.gene)).size} genes with study extracts
        </p>
      )}
    </>
  );
}
