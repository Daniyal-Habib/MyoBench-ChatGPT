"use client";
import { useEffect, useState } from "react";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import {
  Download,
  ArrowRight,
  Copy,
  Archive,
  Trash,
  Play,
  Square,
  Edit3,
  Save,
} from "lucide-react";
import {
  useApp,
  useData,
  base,
  request,
  Box,
  Waiting,
  ErrorBox,
  Empty,
  Raw,
  Source,
  SaveRun,
  Notes,
  Select,
  ExportJSON,
  Level,
  Facts,
  Table,
  pct,
  fmt,
  day,
  type Rec,
  type Benchmark,
  type Experiment,
  type Settings,
} from "./lib";
import { Availability, Frontier } from "./diagnostics";
import { Forest, Plot } from "./charts";
import { ClinicalPanel, PublicPanel, type ClinicalBenchmark } from "./outcomes";
import { ReportBuilder } from "./builder";
export function Genes() {
  const { id, genes, go, studies, inspect } = useApp(),
    [search, set] = useState(""),
    [subtype, filter] = useState("All"),
    [ix, choose] = useState(0);
  const g = genes.find((x) => x.symbol === (id || "SGCB")) ?? genes[0];
  if (!g) return <Empty>Registry unavailable.</Empty>;
  const tr = g.transcripts[ix],
    linked = studies.filter((s) => s.gene === g.symbol);
  return (
    <div className="inspector">
      <Box title="Gene directory">
        <input
          type="search"
          placeholder="Search genes"
          aria-label="Search genes"
          value={search}
          onChange={(e) => set(e.target.value)}
        />
        <Select
          label="Subtype"
          value={subtype}
          options={[...new Set(["All", ...genes.map((x) => x.subtype)])]}
          onChange={filter}
        />
        {genes
          .filter(
            (x) =>
              (subtype === "All" || x.subtype === subtype) &&
              [x.symbol, x.name, x.protein, ...x.aliases]
                .join(" ")
                .toLowerCase()
                .includes(search.toLowerCase()),
          )
          .map((x) => (
            <button
              className={"plain row line " + (g === x ? "active" : "")}
              key={x.symbol}
              onClick={() => go("Gene Explorer", x.symbol)}
            >
              {x.symbol}
              <small>{x.location}</small>
            </button>
          ))}
      </Box>
      <div className="stack">
        <Box
          title={g.symbol + " · " + g.name}
          tools={<Source href={g.reference} text="MedlinePlus" />}
        >
          <div className="actions">
            <span className="badge">{g.subtype}</span>
            <small>Reference metadata · {g.verified}</small>
          </div>
          <p>
            {g.phenotype}. {g.function}.
          </p>
          <Facts
            data={{
              protein: g.protein,
              protein_aa: g.protein_length,
              mass_Da: g.mass_da,
              locus: g.location,
              inheritance: g.inheritance,
              assembly: g.assembly,
              genomic_span_bp: g.genomic_span_bp,
              transcript_nt: tr?.length_nt,
              CDS_nt: tr?.coding_length_nt,
              translation_aa: tr?.translation_aa,
              cardiac: g.cardiac,
              respiratory: g.respiratory,
              research_status: g.research_status,
              Ensembl: g.ensembl_id,
              NCBI: g.ncbi_id,
              UniProt: g.uniprot_id,
              aliases: g.aliases.join(", "),
            }}
          />
          <small>
            Lengths are specific to the selected transcript. Protein mass refers
            to the UniProt canonical record. A dash means unavailable.
          </small>
          <Raw title="Reference record" data={g} />
        </Box>
        {tr && (
          <Box
            title="Transcript lengths · nt"
            tools={<Source href={tr.source} text="Ensembl" />}
          >
            <Select
              label="Versioned transcript"
              value={String(ix)}
              options={g.transcripts.map((x, i) => [String(i), x.accession])}
              onChange={(v) => choose(+v)}
            />
            <div className="stack">
              {g.transcripts.map((x, i) => (
                <button
                  className="plain line"
                  key={x.accession}
                  onClick={() => choose(i)}
                >
                  <small>{x.accession}</small>
                  <meter
                    max={Math.max(...g.transcripts.map((x) => x.length_nt))}
                    value={x.length_nt}
                  />
                  <span>{fmt(x.length_nt)} nt</span>
                </button>
              ))}
            </div>
            <div className="line">
              <button onClick={() => inspect(tr.accession, tr)}>
                Inspect {tr.refseq || tr.accession}
              </button>
              <button
                onClick={() =>
                  go("Measurement Auditor", "length-" + g.symbol.toLowerCase())
                }
              >
                Audit primary transcript
                <ArrowRight />
              </button>
            </div>
          </Box>
        )}
        <Box title="Associated studies">
          {linked.length ? (
            linked.map((s) => (
              <button
                className="plain row line"
                key={s.id}
                onClick={() => go("Benchmarks", s.id)}
              >
                {s.title}
                <ArrowRight />
              </button>
            ))
          ) : (
            <Empty>No linked study extract</Empty>
          )}
        </Box>
      </div>
    </div>
  );
}
function Result({ r }: { r: Benchmark }) {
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
type Evaluation = Benchmark | ClinicalBenchmark;
export function Benchmarks() {
  const { page, id } = useApp();
  const [scope, setScope] = useState(
    id === "lnpdb-coverage" ? "public" : "trials",
  );
  const switchable = ["Uncertainty", "Pareto Analysis"].includes(page);
  return (
    <>
      {switchable && (
        <div className="actions">
          <Select
            label="Evidence collection"
            options={[
              ["trials", "Published studies"],
              ["public", "LNPDB · Publication coverage"],
            ]}
            value={scope}
            onChange={setScope}
          />
        </div>
      )}
      {switchable && scope === "public" ? (
        <PublicPanel front={page === "Pareto Analysis"} />
      ) : (
        <TrialBenchmarks />
      )}
    </>
  );
}
function TrialBenchmarks() {
  const { studies: all, page, id, settings, inspect } = useApp(),
    studies = all.filter(
      (s) => page !== "Pareto Analysis" || s.kind !== "clinical",
    ),
    multi = ["Comparisons", "Pareto Analysis"].includes(page),
    pareto = page === "Pareto Analysis";
  const [endpoints, setEndpoints] = useState<Record<string, string>>({});
  const [normal, setNormal] = useState(false),
    [report, set] = useState(
      studies.find((s) => s.id === id)?.id || studies[0]?.id,
    ),
    [ids, select] = useState(
      studies.slice(0, pareto ? 24 : 2).map((s) => s.id),
    ),
    [level, confidence] = useState(settings.level),
    [method, choose] = useState("wilson");
  const [x, axisX] = useState(dims[0]),
    [y, axisY] = useState(dims[1]),
    [dx, setX] = useState("max"),
    [dy, setY] = useState("max"),
    [tolerance, tol] = useState(0);
  const kind = pareto ? "pareto" : multi ? "compare" : "reproduce";
  const study = studies.find((s) => s.id === report);
  const clinical = study?.kind === "clinical";
  const hasMeans = clinical && study?.rows.some((r) => r.statistic === "mean");
  const params = pareto
    ? {
        report_ids: ids,
        dimensions: [x, y],
        directions: { [x]: dx, [y]: dy },
        tolerance,
      }
    : multi
      ? { report_ids: ids, level, method }
      : clinical
        ? {
            report_id: report,
            assume_normal: hasMeans && normal,
            level: normal ? level : 0.95,
          }
        : { report_id: report, level, method };
  const valid = multi ? ids.length > 1 && (!pareto || x !== y) : !!report;
  const q = useData<
    Evaluation | { reports: Evaluation[]; checks: Rec[] } | Pareto
  >("benchmarks/" + kind, params, valid);
  const r = q.data,
    reports = r ? ("reports" in r ? r.reports : "source" in r ? [r] : []) : [];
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
          <div className="actions">
            {studies.map((s) => (
              <label key={s.id} className="check">
                <input
                  type="checkbox"
                  checked={ids.includes(s.id)}
                  onChange={(e) =>
                    select(
                      e.target.checked
                        ? [...ids, s.id]
                        : ids.filter((v) => v !== s.id),
                    )
                  }
                />
                {s.title}
              </label>
            ))}
          </div>
        )}
        <div className="fields">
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
          {pareto ? (
            <>
              <Select
                label="X axis"
                value={x}
                options={dims}
                onChange={axisX}
              />
              <Select
                label="X direction"
                value={dx}
                options={["max", "min"]}
                onChange={setX}
              />
              <Select
                label="Y axis"
                value={y}
                options={dims}
                onChange={axisY}
              />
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
            </>
          ) : !multi && clinical ? (
            <>
              {hasMeans ? (
                <label className="check">
                  <input
                    type="checkbox"
                    checked={normal}
                    onChange={(e) => setNormal(e.target.checked)}
                  />
                  Assume independent participants and approximate normality
                  within each visit for exploratory t intervals
                </label>
              ) : (
                <p>
                  Adjusted differences retain the published confidence levels.
                </p>
              )}
              {hasMeans && normal && (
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
          <Empty>Select at least two studies and distinct objectives.</Empty>
        ) : q.isPending ? (
          <Waiting />
        ) : (
          <ErrorBox error={q.error} />
        )}
      </Box>
      {r && "cards" in r && (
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
                  (c.blocked_by as string[])?.length
                    ? [
                        "Comparison blocked by " +
                          (c.blocked_by as string[]).join(", "),
                      ]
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
            <ClinicalPanel
              key={a.id}
              result={a}
              selected={endpoints[a.id]}
              setLabel={(v) => setEndpoints((old) => ({ ...old, [a.id]: v }))}
            />
          ) : (
            <Result key={a.id} r={a} />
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
export function Jobs() {
  const { id, experiments, go, page } = useApp(),
    cache = useQueryClient(),
    exporting = page !== "Experiments";
  const [archived, toggle] = useState(false);
  const list = experiments.filter(
    (e) =>
      (!e.archived || archived || e.id === id) &&
      (!exporting || e.status === "completed"),
  );
  const item = list.find((e) => e.id === id) || list[0];
  const path = "experiments/" + item?.id;
  const query = useData<Experiment>(path, undefined, !!item),
    e = query.data;
  const [log, append] = useState<Rec[]>([]);
  useEffect(() => {
    append([]);
    if (!item) return;
    const stream = new EventSource(base + "jobs/" + item.id + "/events");
    stream.onmessage = (event) => {
      append((prev) => [...prev, JSON.parse(event.data)]);
      cache.invalidateQueries({ queryKey: [path] });
    };
    stream.addEventListener("done", () => {
      stream.close();
      cache.invalidateQueries({ queryKey: [path] });
      cache.invalidateQueries({ queryKey: ["experiments"] });
    });
    stream.onerror = () => stream.close();
    return () => stream.close();
  }, [path, item?.id, cache]);
  const mutate = useMutation({
    mutationFn: async (action: string) => {
      if (action === "delete")
        return request<Experiment>(path, undefined, "DELETE");
      return request<Experiment>(
        path + "/" + action,
        action === "rename" ? { name: prompt("New name", e?.name) } : {},
      );
    },
    onSuccess: async (r, action) => {
      await cache.invalidateQueries({ queryKey: ["experiments"] });
      cache.invalidateQueries({ queryKey: [path] });
      go("Experiments", action === "delete" ? "" : r.id);
    },
  });
  return (
    <>
      {page === "Reports" && <ReportBuilder />}
      <Box
        title={exporting ? "Completed analyses" : "Saved experiments"}
        tools={
          <label className="check">
            <input
              type="checkbox"
              checked={archived}
              onChange={(v) => toggle(v.target.checked)}
            />
            Include archived
          </label>
        }
      >
        {list.length ? (
          list.map((x) => (
            <button
              className={"plain row line " + (item.id === x.id ? "active" : "")}
              key={x.id}
              onClick={() => go(page, x.id)}
            >
              <b>{x.name}</b>
              <small>
                {x.kind} · {day(x.created)} · {fmt(x.elapsed)} s
              </small>
              <span className={"badge " + x.status}>{x.status}</span>
            </button>
          ))
        ) : (
          <Empty>
            No available experiments.{" "}
            <button className="link" onClick={() => go("Benchmarks")}>
              Save a benchmark
            </button>
          </Empty>
        )}
      </Box>
      <ErrorBox error={query.error || mutate.error} />
      {e && (
        <Box title={e.name} tools={<span className="badge">{e.project}</span>}>
          {!exporting && (
            <div className="actions">
              {["running", "queued"].includes(e.status) ? (
                <button onClick={() => mutate.mutate("cancel")}>
                  <Square />
                  Cancel
                </button>
              ) : (
                <button
                  className="primary"
                  disabled={mutate.isPending}
                  onClick={() => mutate.mutate("run")}
                >
                  <Play />
                  {e.status === "draft" ? "Run" : "Re-run"}
                </button>
              )}
              <button onClick={() => mutate.mutate("duplicate")}>
                <Copy />
                Duplicate
              </button>
              <button onClick={() => mutate.mutate("rename")}>
                <Edit3 />
                Rename
              </button>
              <button onClick={() => mutate.mutate("archive")}>
                <Archive />
                {e.archived ? "Restore" : "Archive"}
              </button>
              <button
                onClick={() => {
                  if (confirm("Permanently delete this experiment?"))
                    mutate.mutate("delete");
                }}
              >
                <Trash />
                Delete
              </button>
            </div>
          )}
          {e.status === "completed" && (
            <div className="actions">
              {["pdf", "html", "md", "csv", "json"].map((f) => (
                <a
                  key={f}
                  className="btn"
                  href={base + "reports/" + e.id + "?format=" + f}
                >
                  <Download />
                  {f.toUpperCase()}
                </a>
              ))}
            </div>
          )}
          <ErrorBox error={e.error} />
          <Facts
            data={{
              status: e.status,
              method: e.kind,
              elapsed_s: e.elapsed,
              created: day(e.created),
            }}
          />
          {e.result && <Raw title="Stored results" data={e.result} />}
          <Raw title="Job events" data={log} />
          <Raw title="Configuration and reproducibility" data={e} />
        </Box>
      )}
    </>
  );
}
export function Config() {
  const { settings, page } = useApp(),
    cache = useQueryClient();
  const [form, set] = useState<Settings>(() => {
    const { theme, level, workers, memory_mb, precision, unit } = settings;
    return { theme, level, workers, memory_mb, precision, unit };
  });
  const save = useMutation({
    mutationFn: () => request<Settings>("settings", form),
    onSuccess: (v) => cache.setQueryData(["settings", undefined], v),
  });
  if (page === "Methodology")
    return (
      <Box title="Retrospective calculations">
        <h2>Reported and reproduced percentages</h2>
        <p>
          Each endpoint retains its numerator and denominator. Percentages equal
          100 × events / n. Match tolerance is half a unit at the source
          precision. Missing inputs stay unavailable.
        </p>
        <h2>Uncertainty</h2>
        <p>
          Wilson score and exact binomial intervals describe the fraction of
          participants with each event. Independence within an endpoint is an
          assumption. Participants may appear in multiple rows. Do not pool
          endpoints.
        </p>
        <h2>Comparison</h2>
        <p>
          Clinical context, methods and overlap are checked before distribution
          testing. Pareto analysis compares reporting dimensions only. No
          therapeutic recommendations are made.
        </p>
        <a className="link" href="/docs">
          Open API reference <ArrowRight />
        </a>
      </Box>
    );
  return (
    <>
      <Box title="Workbench defaults">
        <form
          className="stack"
          onSubmit={(e) => {
            e.preventDefault();
            save.mutate();
          }}
        >
          <div className="fields">
            <Select
              label="Theme"
              value={form.theme}
              options={["light", "dark", "system"]}
              onChange={(v) => set({ ...form, theme: v as Settings["theme"] })}
            />
            <Level
              value={form.level}
              onChange={(v) => set({ ...form, level: v })}
            />
            <label>
              Default unit
              <input
                required
                value={form.unit}
                onChange={(e) => set({ ...form, unit: e.target.value })}
              />
            </label>
            {(["precision", "workers", "memory_mb"] as const).map((k, i) => (
              <label key={k}>
                {
                  [
                    "Decimal places",
                    "Worker limit",
                    "DuckDB memory limit (MB)",
                  ][i]
                }
                <input
                  required
                  type="number"
                  min={[0, 1, 128][i]}
                  max={[10, 8, 16384][i]}
                  value={form[k]}
                  onChange={(e) => set({ ...form, [k]: +e.target.value })}
                />
              </label>
            ))}
          </div>
          <div className="actions">
            <button className="primary" disabled={save.isPending}>
              <Save />
              Save settings
            </button>
            {save.isSuccess && <span>Saved</span>}
          </div>
          <ErrorBox error={save.error} />
        </form>
      </Box>
      <Box title="Local environment">
        <Facts
          data={{
            storage: (settings as unknown as Rec).storage,
            version: (settings as unknown as Rec).version,
            MCP: "python -m myobench.mcp_server",
          }}
        />
        <button onClick={() => cache.removeQueries({ type: "inactive" })}>
          Clear inactive query cache
        </button>
        <Raw title="Dependencies and preferences" data={settings} />
      </Box>
    </>
  );
}
