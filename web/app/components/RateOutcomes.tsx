"use client";
import { useState } from "react";
import {
  Box,
  Facts,
  Notes,
  Raw,
  Source,
  fmt,
  pct,
  type Benchmark,
  useApp,
} from "../lib";
import { Forest, Plot } from "../charts";

export function RateOutcomes({ r }: { r: Benchmark }) {
  const { inspect, settings } = useApp(),
    [hot, hover] = useState("");
  const rows = r.rows.map((x) => ({
    endpoint: x.label,
    n: x.n,
    events: x.events,
    reported_pct: x.reported,
    reproduced_pct: x.reproduced,
    ...(r.rows.some((t) => t.reported_ci)
      ? {
          reported_CI: x.reported_ci
            ?.map((a) => fmt(a, settings.precision))
            .join(" – "),
        }
      : {}),
    calculated_CI: x.ci?.map((a) => fmt(a, settings.precision)).join(" – "),
    delta_pp: x.delta,
    status: x.status,
  }));
  return (
    <Box
      title={r.source.title}
      tools={<Source text={r.source.locator} href={r.source.source} />}
    >
      <p>
        {r.source.cohort} · {r.source.time} · {r.source.method}
      </p>
      <Facts
        data={{
          endpoints: r.summary.rows,
          matched: r.summary.matches,
          completeness: pct(r.summary.completeness),
          CI_coverage: pct(r.summary.uncertainty_coverage),
        }}
      />
      <h2>
        {r.rows.some((row) => row.ci)
          ? "Event rates · " +
            pct(r.level) +
            " calculated " +
            r.method +
            " intervals"
          : "Sample size coverage"}
      </h2>
      {r.rows.some((row) => row.ci) ? (
        <Forest data={r} hover={hot} setHover={hover} />
      ) : (
        <Plot
          data={r.rows
            .filter((row) => row.n !== null)
            .map((row) => ({ x: row.label, y: row.n!, name: row.label }))}
          type="bar"
          title="Reported sample sizes"
          x="Reported group"
          y="Sample size (n)"
          source={r.source.title + " · " + r.source.locator}
        />
      )}
      <div className="scroll">
        <table>
          <thead>
            <tr>
              {Object.keys(rows[0] || {}).map((x) => (
                <th key={x}>{x.replaceAll("_", " ")}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {rows.map((row, i) => (
              <tr
                key={i}
                onMouseEnter={() => hover(row.endpoint)}
                onMouseLeave={() => hover("")}
                className={hot === row.endpoint ? "active" : ""}
              >
                {Object.values(row).map((v, j) => (
                  <td key={j}>
                    <button
                      className="plain"
                      onClick={() =>
                        inspect(row.endpoint, {
                          input: r.source.rows[i],
                          derived: r.rows[i],
                          source: r.source.source,
                          method: r.method,
                          level: r.level,
                          formula: "100 × events / n",
                        })
                      }
                    >
                      {fmt(v, settings.precision)}
                    </button>
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {r.model.curve && (
        <Plot
          title="Calibration"
          source={r.source.title}
          x="Predicted probability"
          y="Observed fraction"
          data={r.model.curve.map((v) => ({ x: v.predicted, y: v.observed }))}
        />
      )}
      {r.rows.some((x) => x.delta != null) && (
        <details>
          <summary>Rounding residuals</summary>
          <Plot
            title="Residuals"
            x="Reproduced (%)"
            y="Difference (pp)"
            source={r.source.title}
            data={r.rows
              .filter((x) => x.delta != null)
              .map((x) => ({ x: x.reproduced!, y: x.delta!, name: x.label }))}
          />
        </details>
      )}
      <Notes items={r.warnings} />
      <Raw title="Assumptions, provenance and calculations" data={r} />
    </Box>
  );
}
