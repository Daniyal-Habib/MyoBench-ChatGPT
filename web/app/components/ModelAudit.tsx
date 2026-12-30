"use client";
import { useState } from "react";
import { useMutation } from "@tanstack/react-query";
import { Plot } from "../charts";
import {
  Box,
  ErrorBox,
  ExportJSON,
  Facts,
  Notes,
  Raw,
  SaveRun,
  Select,
  Table,
  request,
  fmt,
  type Dataset,
} from "../lib";

interface Agreement {
  n: number;
  mae: number;
  rmse: number;
  afe: number;
  aafe: number;
  within_twofold: number;
  leave_one_out_aafe: [number, number] | null;
  pairs: {
    row: number;
    observed: number;
    predicted: number;
    residual: number;
    ratio: number;
  }[];
  warnings: string[];
  assumptions: string[];
}

export function ModelAudit({ d, onBack }: { d: Dataset; onBack: () => void }) {
  const demo = d.category === "Software demo";
  const numeric = d.numeric_columns;
  const initial = numeric.includes("observed") ? "observed" : numeric[0] || "";
  const [observed, setObserved] = useState(initial);
  const [predicted, setPredicted] = useState(
    numeric.includes("predicted") && initial !== "predicted"
      ? "predicted"
      : numeric.find((c) => c !== initial) || "",
  );
  const [endpoint, setEndpoint] = useState(demo ? "Grid count" : "");
  const [locator, setLocator] = useState(
    demo ? "examples/grid-counts.csv" : "",
  );
  const [confirmed, confirm] = useState(false);
  const [view, changeView] = useState("residual");
  const unit = d.units[observed] || "";
  const matched = unit && unit === d.units[predicted] && observed !== predicted;
  const params = {
    dataset_id: d.id,
    observed,
    predicted,
    endpoint,
    locator,
    unit,
    confirmed,
  };
  const run = useMutation({
    mutationFn: (p: typeof params) =>
      request<Agreement>("statistics/model-audit", p),
  });
  const current = JSON.stringify(run.variables) === JSON.stringify(params);
  const result = current && run.data;
  const residual = view === "residual";
  return (
    <>
      <Box
        title="Matched-pair agreement"
        tools={<button onClick={onBack}>Back to statistics</button>}
      >
        <form
          className="stack"
          onSubmit={(e) => {
            e.preventDefault();
            run.mutate(params);
          }}
        >
          <p>
            <strong>{d.name}</strong> · {d.source} · {d.version}
          </p>
          <p>
            {demo
              ? "Software demo. Compare integer grid counts with rounded disk areas."
              : "Use a published table of matched observations and existing model outputs, such as a PBPK validation table. Include one positive endpoint and one series. No values are predicted here."}
          </p>
          <div className="fields">
            <Select
              label="Observed column"
              options={numeric}
              value={observed}
              onChange={(v) => {
                setObserved(v);
                confirm(false);
              }}
            />
            <Select
              label="Predicted column"
              options={numeric}
              value={predicted}
              onChange={(v) => {
                setPredicted(v);
                confirm(false);
              }}
            />
            <label>
              Endpoint
              <input
                required
                readOnly={demo}
                value={endpoint}
                onChange={(e) => {
                  setEndpoint(e.target.value);
                  confirm(false);
                }}
              />
            </label>
            <label>
              Source table or figure
              <input
                required
                readOnly={demo}
                value={locator}
                onChange={(e) => {
                  setLocator(e.target.value);
                  confirm(false);
                }}
              />
            </label>
          </div>
          {matched ? (
            <p>Shared unit · {unit}</p>
          ) : (
            <Notes
              items={[
                "Choose two different numeric columns. Enter the same explicit unit for each at import.",
              ]}
            />
          )}
          {!demo && (
            <label className="check">
              <input
                type="checkbox"
                checked={confirmed}
                required
                onChange={(e) => confirm(e.target.checked)}
              />
              I checked the source and matched each published pair for one
              study, endpoint, series and scale.
            </label>
          )}
          <button className="primary" disabled={!matched || run.isPending}>
            Calculate agreement
          </button>
          {current && <ErrorBox error={run.error} />}
        </form>
      </Box>
      {result && (
        <Box
          title="Agreement results"
          tools={
            <div className="actions">
              <ExportJSON data={result} />
              <SaveRun
                kind="model_audit"
                params={params}
                name={d.name + " · Agreement"}
              />
            </div>
          }
        >
          <div className="stack">
            <Facts
              data={{
                pairs: result.n,
                ["MAE (" + unit + ")"]: result.mae,
                ["RMSE (" + unit + ")"]: result.rmse,
                "Geometric bias (AFE)": result.afe,
                "Absolute fold error (AAFE)": result.aafe,
                "Within twofold": result.within_twofold + " / " + result.n,
                "Omit one · AAFE":
                  result.leave_one_out_aafe
                    ?.map((v) => fmt(v, 5))
                    .join(" – ") ?? "Unavailable",
              }}
            />
            <p>
              AFE above one indicates an upward bias. AAFE measures the typical
              magnitude of the discrepancy regardless of direction. Both equal
              one for perfect agreement.
            </p>
            <Notes items={result.warnings} />
            {result.assumptions.map((text) => (
              <p key={text}>{text}</p>
            ))}
            <Select
              label="Display"
              options={[
                ["residual", "Residuals"],
                ["predicted", "Predicted versus observed"],
              ]}
              value={view}
              onChange={changeView}
            />
            <Plot
              title={
                residual ? "Residuals by observation" : "Paired observations"
              }
              source={d.name + " · " + locator}
              x={"Observed (" + unit + ")"}
              y={
                (residual ? "Predicted − observed" : "Predicted") +
                " (" +
                unit +
                ")"
              }
              data={result.pairs.map((p) => ({
                x: p.observed,
                y: residual ? p.residual : p.predicted,
                name: "Row " + p.row,
              }))}
            />
            {result.n > 100 && (
              <small>
                The table previews 100 pairs. The plot and JSON include all{" "}
                {result.n}.
              </small>
            )}
            <Table rows={result.pairs.slice(0, 100)} />
            <Raw data={{ params, result }} />
          </div>
        </Box>
      )}
    </>
  );
}
