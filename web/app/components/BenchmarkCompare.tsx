"use client";
import { useState } from "react";
import {
  Box,
  Empty,
  ErrorBox,
  ExportJSON,
  Level,
  Notes,
  Raw,
  SaveRun,
  Select,
  Table,
  Waiting,
  pct,
  type Benchmark,
  useApp,
  useData,
} from "../lib";
import { Availability } from "../diagnostics";
import { ClinicalOutcomes, type ClinicalBenchmark } from "./ClinicalOutcomes";
import { RateOutcomes } from "./RateOutcomes";
import { StudySelection } from "./StudySelection";

type Evaluation = Benchmark | ClinicalBenchmark;
interface ComparisonCheck {
  left: string;
  right: string;
  blocked_by?: string[];
  interpretation: string;
}
export function BenchmarkCompare() {
  const { studies, page, id, settings } = useApp();
  const multi = page === "Comparisons";
  const [endpoints, setEndpoints] = useState<Record<string, string>>({});
  const [normal, setNormal] = useState(false),
    [report, set] = useState(
      studies.find((s) => s.id === id)?.id || studies[0]?.id,
    ),
    [ids, select] = useState(studies.slice(0, 2).map((s) => s.id)),
    [level, confidence] = useState(settings.level),
    [method, choose] = useState("wilson");
  const kind = multi ? "compare" : "reproduce";
  const study = studies.find((s) => s.id === report);
  const clinical = study?.kind === "clinical";
  const hasMeans = clinical && study?.rows.some((r) => r.statistic === "mean");
  const eligible =
    hasMeans &&
    study.rows.some(
      (r) =>
        r.statistic === "mean" &&
        typeof r.n === "number" &&
        r.n >= 3 &&
        typeof r.sd === "number" &&
        r.sd > 0,
    );
  const params = multi
    ? { report_ids: ids, level, method }
    : clinical
      ? {
          report_id: report,
          assume_normal: Boolean(eligible && normal),
          level: normal ? level : 0.95,
        }
      : { report_id: report, level, method };
  const valid = multi ? ids.length > 1 : !!report;
  const q = useData<
    Evaluation | { reports: Evaluation[]; checks: ComparisonCheck[] }
  >("benchmarks/" + kind, params, valid);
  const r = q.data,
    reports = r ? ("reports" in r ? r.reports : [r]) : [];
  return (
    <>
      <Box
        title="Study selection"
        tools={
          r && (
            <div className="actions">
              <ExportJSON data={r} />
              <SaveRun
                kind={kind}
                params={params}
                name={page + " · " + (multi ? ids.join(", ") : report)}
              />
            </div>
          )
        }
      >
        {multi && (
          <StudySelection studies={studies} ids={ids} select={select} />
        )}
        <div className="fields study-fields">
          {!multi && (
            <Select
              label="Published study"
              options={studies.map((s) => [s.id, s.title])}
              value={report}
              onChange={(v) => {
                set(v);
                setNormal(false);
              }}
            />
          )}
          {!multi && clinical ? (
            <>
              {eligible ? (
                <label className="check">
                  <input
                    type="checkbox"
                    checked={normal}
                    onChange={(e) => setNormal(e.target.checked)}
                  />
                  Assume independent participants and approximate normality
                  within each visit for exploratory t intervals
                </label>
              ) : hasMeans ? (
                <p>
                  Mean intervals need a reported sample size of at least three
                  and a positive SD.
                </p>
              ) : study.rows[0]?.statistic === "count" ? (
                <p>
                  Published case counts only. No population interval is
                  inferred.
                </p>
              ) : (
                <p>
                  Adjusted differences retain the published confidence levels.
                </p>
              )}
              {eligible && normal && (
                <Level value={level} onChange={confidence} />
              )}
            </>
          ) : multi &&
            ids.every((v) =>
              studies.some((s) => s.id === v && s.kind === "clinical"),
            ) ? (
            <p>Published summaries only. No pooling across outcomes.</p>
          ) : (
            <>
              <Select
                label="Interval method"
                options={[
                  ["wilson", "Wilson score"],
                  ["exact", "Exact binomial"],
                ]}
                value={method}
                onChange={choose}
              />
              <Level value={level} onChange={confidence} />
            </>
          )}
        </div>
        {!valid ? (
          <Empty>Select at least two studies.</Empty>
        ) : q.isPending ? (
          <Waiting />
        ) : (
          <ErrorBox error={q.error} />
        )}
      </Box>
      {r && "reports" in r && (
        <Box title="Comparability">
          <Table
            rows={r.reports.map((a) => ({
              study: a.source.title,
              gene: a.source.gene,
              method: a.source.method,
              window: a.source.time,
              completeness: pct(a.summary.completeness),
              matched: a.summary.matches,
              verified: a.summary.verified,
            }))}
          />
          {r.checks.map((c, i) => (
            <div key={i}>
              <b>
                {String(c.left)} / {String(c.right)}
              </b>
              <Notes
                items={
                  c.blocked_by?.length
                    ? ["Comparison blocked by " + c.blocked_by.join(", ")]
                    : []
                }
              />
              <Raw title={String(c.interpretation)} data={c} />
            </div>
          ))}
        </Box>
      )}
      <section className={multi ? "split" : "stack"}>
        {reports.map((a) =>
          a.kind === "clinical" ? (
            <ClinicalOutcomes
              key={a.id}
              result={a}
              selected={endpoints[a.id]}
              setLabel={(v) => setEndpoints((old) => ({ ...old, [a.id]: v }))}
            />
          ) : (
            <RateOutcomes key={a.id} r={a} />
          ),
        )}
      </section>
      {page === "Uncertainty" &&
        reports
          .filter((a): a is Benchmark => a.kind !== "clinical")
          .map((a) => (
            <Box key={a.id} title="Measurement availability">
              <Availability data={a} />
              <Table
                rows={a.rows.map((x) => ({
                  endpoint: x.label,
                  n: x.n,
                  missing: x.missing.join(", ") || "None",
                  interval: x.ci ? "Calculated" : "Unavailable",
                }))}
              />
              <Raw title="Sensitivity to interval method" data={a.rows} />
            </Box>
          ))}
    </>
  );
}
