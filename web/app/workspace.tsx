"use client";
import { useState, useMemo, useRef, useLayoutEffect } from "react";
import { useForm } from "react-hook-form";
import { z } from "zod";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import {
  useReactTable,
  getCoreRowModel,
  type ColumnDef,
} from "@tanstack/react-table";
import {
  Upload,
  ArrowRight,
  Play,
  ChevronRight,
  ChevronLeft,
  Download,
} from "lucide-react";
import {
  Box,
  Modal,
  ErrorBox,
  Empty,
  Waiting,
  Notes,
  Source,
  SaveRun,
  Select,
  Facts,
  Level,
  Raw,
  Table,
  ExportJSON,
  fmt,
  pct,
  base,
  request,
  useData,
  useApp,
  type DataRow,
  type Dataset,
  type Rec,
  type Quality,
} from "./lib";
import { Correlations } from "./diagnostics";
import { Figure, Plot, palette } from "./charts";
interface Rows {
  columns: string[];
  rows: DataRow[];
  total: number;
}
interface Preview extends Rows {
  token: string;
  format: string;
  encoding: string;
  types: Record<string, string>;
  quality: Quality;
}
const metadata = z.object({
  name: z.string().trim().min(1),
  source: z.string().trim().min(1),
  category: z.string().min(1),
  license: z.string().trim().min(1),
  version: z.string().min(1),
});
export function ImportFile({ close }: { close: () => void }) {
  const { datasets, go } = useApp(),
    cache = useQueryClient();
  const { register, handleSubmit, setValue } = useForm<
    z.infer<typeof metadata>
  >({ defaultValues: { version: "1.0" } });
  const [mapping, map] = useState<Record<string, string>>({}),
    [units, unit] = useState<Record<string, string>>({}),
    [types, type] = useState<Record<string, string>>({}),
    [parent, link] = useState(""),
    [note, annotate] = useState("");
  const preview = useMutation({
    mutationFn: async (file: File) => {
      const f = new FormData();
      f.append("file", file);
      setValue("name", file.name.replace(/\.[^.]+$/, ""));
      return request<Preview>("datasets/preview", f);
    },
    onSuccess: (p) => {
      map(Object.fromEntries(p.columns.map((k) => [k, k])));
      type(p.types);
      unit({});
    },
  });
  const p = preview.data;
  const commit = useMutation({
    mutationFn: async (fields: z.infer<typeof metadata>) => {
      const rename = (dict: Record<string, string>) =>
        Object.fromEntries(
          Object.entries(dict)
            .filter(([, v]) => v.trim())
            .map(([k, v]) => [mapping[k], v]),
        );
      return request<Dataset>("datasets/import", {
        ...metadata.parse(fields),
        token: p?.token,
        mapping,
        types: rename(types),
        units: rename(units),
        parent_id: parent || null,
        metadata: note ? { context: note } : {},
      });
    },
    onSuccess: async (d) => {
      await cache.invalidateQueries({ queryKey: ["datasets"] });
      close();
      go("Datasets", d.id);
    },
  });
  return (
    <Modal title="Import dataset" open onClose={close}>
      <label
        className="drop"
        onDragOver={(e) => e.preventDefault()}
        onDrop={(e) => {
          e.preventDefault();
          if (e.dataTransfer.files[0]) preview.mutate(e.dataTransfer.files[0]);
        }}
      >
        <Upload />
        Drop a local file or choose a file
        <small>CSV, TSV, JSON, JSONL, XLSX or Parquet · 16 MB limit</small>
        <input
          type="file"
          accept=".csv,.tsv,.json,.jsonl,.xlsx,.parquet"
          onChange={(e) => {
            if (e.target.files?.[0]) preview.mutate(e.target.files[0]);
          }}
        />
      </label>
      {preview.isPending && <Waiting />}
      <ErrorBox error={preview.error} />
      {p && (
        <form
          className="stack"
          onSubmit={handleSubmit((f) => commit.mutate(f))}
        >
          <h2>
            Preview · {p.format} {p.encoding}
          </h2>
          <Facts
            data={{
              rows: p.quality.row_count,
              missing: p.quality.missing,
              duplicates: p.quality.duplicates,
              complete: pct(p.quality.completeness),
            }}
          />
          <Table rows={p.rows} />
          <Notes items={p.quality.warnings} />
          <Raw title="Validation details" data={p.quality} />
          <h2>Column mapping</h2>
          <div className="scroll">
            <table>
              <thead>
                <tr>
                  <th>Original</th>
                  <th>Column</th>
                  <th>Type</th>
                  <th>Unit</th>
                </tr>
              </thead>
              <tbody>
                {p.columns.map((k) => (
                  <tr key={k}>
                    <td>{k}</td>
                    <td>
                      <input
                        aria-label={"Column " + k}
                        required
                        value={mapping[k]}
                        onChange={(e) =>
                          map({ ...mapping, [k]: e.target.value })
                        }
                      />
                    </td>
                    <td>
                      <select
                        aria-label={"Type " + k}
                        value={types[k]}
                        onChange={(e) =>
                          type({ ...types, [k]: e.target.value })
                        }
                      >
                        <option>number</option>
                        <option>text</option>
                      </select>
                    </td>
                    <td>
                      <input
                        aria-label={"Unit " + k}
                        value={units[k] || ""}
                        onChange={(e) =>
                          unit({ ...units, [k]: e.target.value })
                        }
                      />
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <h2>Source and version</h2>
          <div className="fields">
            <label>
              Dataset name
              <input required {...register("name")} />
            </label>
            <label>
              Version
              <input required {...register("version")} />
            </label>
            <label>
              Source URL or identifier
              <input required {...register("source")} />
            </label>
            <label>
              License
              <input required {...register("license")} />
            </label>
            <label>
              Category
              <select {...register("category")}>
                {[
                  "General",
                  "AAV",
                  "LNP",
                  "AOC",
                  "RNA",
                  "Gene replacement",
                  "Exon skipping",
                  "Clinical trial",
                  "Natural history",
                  "Molecular properties",
                  "Measurements",
                  "Model evaluation",
                ].map((x) => (
                  <option key={x}>{x}</option>
                ))}
              </select>
            </label>
            <Select
              label="Previous version"
              value={parent}
              onChange={link}
              options={[
                ["", "New dataset"],
                ...datasets.map(
                  (d) => [d.id, d.name + " · " + d.version] as [string, string],
                ),
              ]}
            />
          </div>
          <label>
            Study context
            <textarea
              value={note}
              placeholder="Population, endpoint, method, citation, limitations"
              onChange={(e) => annotate(e.target.value)}
            />
          </label>
          <label className="check">
            <input type="checkbox" required />I checked reuse rights and removed
            identifying information.
          </label>
          <ErrorBox error={commit.error} />
          <button className="primary" disabled={commit.isPending}>
            Confirm import <ArrowRight />
          </button>
        </form>
      )}
    </Modal>
  );
}
function Pick({
  d,
  options,
  onChange,
}: {
  d: Dataset;
  options: Dataset[];
  onChange: (s: string) => void;
}) {
  return (
    <Select
      label="Dataset"
      value={d.id}
      options={options.map((a) => [a.id, a.name + " · v" + a.version])}
      onChange={onChange}
    />
  );
}
function Grid({ d }: { d: Dataset }) {
  const { inspect, settings } = useApp();
  const [query, set] = useState(""),
    [sort, order] = useState(""),
    [desc, reverse] = useState(false),
    [offset, skip] = useState(0);
  const path = "datasets/" + d.id;
  const q = useData<Rows>(
    path +
      "/rows?" +
      new URLSearchParams({
        offset: String(offset),
        limit: "40",
        sort,
        desc: String(desc),
        search: query,
      }),
  );
  const columns = useMemo<ColumnDef<DataRow>[]>(
    () =>
      d.columns.map((id) => ({
        id,
        accessorFn: (r) => r[id],
        size: 155,
        minSize: 85,
      })),
    [d.columns],
  );
  const table = useReactTable({
    columns,
    data: q.data?.rows ?? [],
    getCoreRowModel: getCoreRowModel(),
    columnResizeMode: "onChange",
  });
  const total = q.data?.total ?? 0;
  // A row page stays bounded. For wide imports mount only the columns near
  // the viewport and reserve the omitted space with two presentation cells.
  const scroller = useRef<HTMLDivElement>(null);
  const [full, setFull] = useState(false);
  const [windowX, setWindowX] = useState({ left: 0, width: 1000 });
  const headers = table.getHeaderGroups()[0].headers;
  const virtual = headers.length > 16 && !full;
  const width = table.getTotalSize();
  useLayoutEffect(() => {
    const node = scroller.current;
    if (!node || !virtual) return;
    const measure = () => {
      setWindowX({ left: node.scrollLeft, width: node.clientWidth });
    };
    measure();
    const observer = new ResizeObserver(measure);
    observer.observe(node);
    node.addEventListener("scroll", measure, { passive: true });
    return () => {
      node.removeEventListener("scroll", measure);
      observer.disconnect();
    };
  }, [width, virtual, q.isLoading]);
  let start = 0,
    end = headers.length,
    left = 0,
    right = 0;
  if (virtual) {
    const overscan = 300;
    while (
      start < end - 1 &&
      left + headers[start].getSize() < windowX.left - overscan
    )
      left += headers[start++].getSize();
    while (
      end > start + 1 &&
      width - right - headers[end - 1].getSize() >
        windowX.left + windowX.width + overscan
    )
      right += headers[--end].getSize();
  }
  const space = (pixels: number) =>
    pixels ? (
      <td
        aria-hidden="true"
        style={{ width: pixels, padding: 0, maxWidth: "none" }}
      />
    ) : null;
  return (
    <Box
      title="Observations"
      tools={
        <div className="actions">
          <input
            type="search"
            aria-label="Filter records"
            placeholder="Filter records"
            value={query}
            onChange={(e) => {
              set(e.target.value);
              skip(0);
            }}
          />
          <a
            className="btn"
            href={
              base +
              path +
              "/export?format=csv&search=" +
              encodeURIComponent(query)
            }
          >
            <Download />
            CSV
          </a>
        </div>
      }
    >
      <details>
        <summary>Visible columns</summary>
        <div className="actions">
          {table.getAllLeafColumns().map((c) => (
            <label className="check" key={c.id}>
              <input
                type="checkbox"
                disabled={
                  c.getIsVisible() && table.getVisibleLeafColumns().length === 1
                }
                checked={c.getIsVisible()}
                onChange={c.getToggleVisibilityHandler()}
              />
              {c.id}
            </label>
          ))}
        </div>
      </details>
      <ErrorBox error={q.error} />
      {q.isLoading ? (
        <Waiting />
      ) : (
        <>
          {headers.length > 16 && (
            <label className="check">
              <input
                type="checkbox"
                checked={full}
                onChange={(e) => setFull(e.target.checked)}
              />
              Render all columns for keyboard and screen reader access
            </label>
          )}
          <div
            className="scroll"
            ref={scroller}
            tabIndex={0}
            role="region"
            aria-label="Dataset observations"
          >
            <table
              aria-colcount={headers.length}
              style={{ tableLayout: "fixed", width }}
            >
              <thead>
                <tr>
                  {space(left)}
                  {headers.slice(start, end).map((h, i) => (
                    <th
                      key={h.id}
                      scope="col"
                      aria-colindex={start + i + 1}
                      style={{ width: h.getSize() }}
                    >
                      <button
                        className="plain"
                        onClick={() => {
                          order(h.id);
                          reverse(sort === h.id && !desc);
                          skip(0);
                        }}
                      >
                        {h.id}
                        {d.units[h.id] ? " (" + d.units[h.id] + ")" : ""}
                        {sort === h.id ? (desc ? " ↓" : " ↑") : " ↕"}
                      </button>
                      <span
                        className="grip"
                        onMouseDown={h.getResizeHandler()}
                        onTouchStart={h.getResizeHandler()}
                      />
                    </th>
                  ))}
                  {space(right)}
                </tr>
              </thead>
              <tbody>
                {table.getRowModel().rows.map((r) => (
                  <tr key={r.id}>
                    {space(left)}
                    {r
                      .getVisibleCells()
                      .slice(start, end)
                      .map((c, i) => (
                        <td key={c.id} aria-colindex={start + i + 1}>
                          <button
                            className="plain"
                            onClick={() =>
                              inspect(c.column.id, {
                                row: r.original,
                                dataset: d,
                              })
                            }
                          >
                            {fmt(c.getValue(), settings.precision)}
                          </button>
                        </td>
                      ))}
                    {space(right)}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}
      <div className="line">
        <small>
          {total ? offset + 1 : 0}–{Math.min(offset + 40, total)} of {total}{" "}
          records
        </small>
        <div className="actions">
          <button
            disabled={!offset}
            aria-label="Previous page"
            onClick={() => skip(offset - 40)}
          >
            <ChevronLeft />
          </button>
          <button
            disabled={offset + 40 >= total}
            aria-label="Next page"
            onClick={() => skip(offset + 40)}
          >
            <ChevronRight />
          </button>
        </div>
      </div>
    </Box>
  );
}
export function Explorer() {
  const { datasets, id, go, page } = useApp(),
    m = page === "Molecular Properties";
  const [filter, set] = useState(""),
    items = datasets.filter(
      (d) =>
        !m || d.category.toLowerCase().includes("molecular") || d.id === id,
    ),
    d = items.find((x) => x.id === id) ?? items[0];
  const q = useData<Quality>(
      "datasets/" + d?.id + "/quality",
      !!d ? undefined : null,
      !!d,
    ),
    versions = useData<Dataset[]>(
      "datasets/" + d?.id + "/versions",
      undefined,
      !!d,
    );
  if (!d) return <Empty>Import a dataset to start.</Empty>;
  const quality = q.data;
  return (
    <>
      <Box
        title={d.name}
        tools={
          <button
            className="primary"
            onClick={() =>
              go(
                d.category === "Clinical summaries"
                  ? "Benchmarks"
                  : "Statistical Analysis",
                d.id,
              )
            }
          >
            Analyze <ArrowRight />
          </button>
        }
      >
        <div className="fields">
          <Pick d={d} options={items} onChange={(s) => go(page, s)} />
          <Select
            label="Version history"
            value={d.id}
            onChange={(s) => go(page, s)}
            options={(versions.data || [d]).map((x) => [
              x.id,
              x.version + " · " + x.name,
            ])}
          />
        </div>
        <div className="actions">
          <span className="badge">{d.category}</span>
          <span>{d.classification}</span>
          {d.verification && <small>{d.verification}</small>}
          <Source href={d.source} />
          <small>
            {d.license} · {d.row_count} rows
          </small>
        </div>
        {d.id === "lnpdb-coverage" && (
          <div className="actions">
            <button onClick={() => go("Uncertainty", d.id)}>
              Leave one paper out
            </button>
            <button onClick={() => go("Pareto Analysis", d.id)}>
              Annual frontier
            </button>
          </div>
        )}
        <Raw title="Provenance and mapping" data={d} />
      </Box>
      {quality ? (
        <Box
          title="Data quality"
          tools={
            <span className="badge good">
              {pct(quality.completeness)} complete
            </span>
          }
        >
          <Facts
            data={{
              rows: quality.row_count,
              columns: quality.column_count,
              missing: quality.missing,
              duplicates: quality.duplicates,
            }}
          />
          <Notes items={quality.warnings} />
          {page === "Data Quality" && (
            <Table
              rows={Object.entries(quality.columns).map(([column, s]) => ({
                column,
                ...s,
              }))}
            />
          )}
          <Raw title="Column diagnostics" data={quality} />
        </Box>
      ) : (
        <ErrorBox error={q.error} />
      )}
      {m && <Properties d={d} />}
      <Grid key={d.id} d={d} />
      <Box
        title="Dataset directory"
        tools={
          <input
            type="search"
            aria-label="Find dataset"
            placeholder="Find dataset"
            value={filter}
            onChange={(e) => set(e.target.value)}
          />
        }
      >
        {items
          .filter((x) => x.name.toLowerCase().includes(filter.toLowerCase()))
          .map((x) => (
            <button
              className="plain row line"
              key={x.id}
              onClick={() => go(page, x.id)}
            >
              {x.name}
              <small>
                {x.category} · {x.row_count} rows
              </small>
            </button>
          ))}
      </Box>
    </>
  );
}
interface Summary {
  count: number;
  missing: number;
  mean: number;
  median: number;
  std: number;
  min: number;
  max: number;
  q1: number;
  q3: number;
  histogram: { lower: number; upper: number; count: number }[];
  ecdf: { x: number; y: number }[];
  qq: { x: number; y: number }[];
  kde: { x: number; y: number }[];
}
interface Results {
  method: string;
  warnings: string[];
  assumptions: string[];
  columns?: Record<string, Summary>;
  intervals?: Rec[];
  pairs?: Rec[];
  statistic?: number;
  effect?: number;
  p?: number;
  effect_method?: string;
}
function Violin({
  s,
  label,
  source,
}: {
  s: Summary;
  label: string;
  source: string;
}) {
  // The server supplies the full density grid and quantiles. Mirror only
  // for display, without generating or duplicating observations.
  const grid = s.kde ?? [];
  const peak = Math.max(0, ...grid.map((p) => p.y));
  if (!peak || !(s.max > s.min))
    return (
      <Empty>
        A density requires at least three observations with variation.
      </Empty>
    );
  const x = (v: number) => 54 + (452 * (v - s.min)) / (s.max - s.min);
  const outline = (side: number) =>
    grid.map((p) => x(p.x) + "," + (84 + side * (p.y / peak) * 58));
  const title = "Violin plot · " + label;
  return (
    <Figure title={title} source={source}>
      <svg width="100%" viewBox="0 0 560 202" role="img" aria-label={title}>
        <title>
          {label} · quartiles {fmt(s.q1)}, {fmt(s.median)}, {fmt(s.q3)}
        </title>
        <polygon
          points={[...outline(-1), ...outline(1).reverse()].join(" ")}
          fill={palette[0]}
          fillOpacity={0.24}
          stroke={palette[0]}
          strokeWidth={1.5}
        />
        <line
          x1={x(s.q1)}
          x2={x(s.q3)}
          y1={84}
          y2={84}
          stroke="currentColor"
          strokeLinecap="round"
          strokeWidth={6}
        >
          <title>
            Interquartile range · {fmt(s.q1)} to {fmt(s.q3)}
          </title>
        </line>
        <circle
          cx={x(s.median)}
          cy={84}
          r={6}
          stroke="currentColor"
          strokeWidth={2}
          fill="white"
        >
          <title>Median · {fmt(s.median)}</title>
        </circle>
        {grid.map((p, i) => (
          <rect
            key={i}
            x={x(p.x) - 3.6}
            y={24}
            height={120}
            width={7.2}
            fill="transparent"
          >
            <title>
              {label} · {fmt(p.x)} · density {fmt(p.y, 6)}
            </title>
          </rect>
        ))}
        {[s.min, s.median, s.max].map((v, i) => (
          <text
            key={i}
            x={x(v)}
            y={i === 1 ? 16 : 162}
            textAnchor="middle"
            fontSize={12}
            fill="currentColor"
          >
            {fmt(v)}
          </text>
        ))}
        <text
          x={280}
          y={190}
          fill="currentColor"
          fontSize={12}
          textAnchor="middle"
        >
          Mirrored density · bar = middle 50% · dot = median
        </text>
      </svg>
      <small>
        Density shown over the observed range. Smoothness depends on the sample
        size and bandwidth.
      </small>
    </Figure>
  );
}

function Distribution({
  s,
  name,
  d,
}: {
  s: Summary;
  name: string;
  d: Dataset;
}) {
  const [plot, set] = useState("Histogram");
  const label = name + " (" + (d.units[name] || "unit unspecified") + ")",
    source = d.name + " · n = " + s.count + " · " + s.missing + " missing";
  const values =
    plot === "Histogram"
      ? s.histogram?.map((p) => ({
          x: fmt(p.lower, 2),
          y: p.count,
          name: fmt(p.lower) + " to " + fmt(p.upper),
        }))
      : plot === "ECDF"
        ? s.ecdf
        : plot === "Q–Q"
          ? s.qq
          : s.kde;
  const pos = (n: number) => 35 + ((n - s.min) / (s.max - s.min)) * 480;
  return (
    <Box
      title={label}
      tools={
        <select
          aria-label="Distribution plot"
          value={plot}
          onChange={(e) => set(e.target.value)}
        >
          {["Histogram", "Box plot", "ECDF", "Q–Q", "Density", "Violin"].map(
            (x) => (
              <option key={x}>{x}</option>
            ),
          )}
        </select>
      }
    >
      <Facts data={{ n: s.count, mean: s.mean, median: s.median, sd: s.std }} />
      {plot === "Violin" ? (
        <Violin s={s} label={label} source={source} />
      ) : plot === "Box plot" ? (
        s.min < s.max ? (
          <Figure
            title={label}
            source={source + " · range, quartiles and median"}
          >
            <svg viewBox="0 0 550 95" width="100%">
              <line x1="35" x2="515" y1="40" y2="40" stroke="currentColor" />
              <rect
                x={pos(s.q1)}
                width={pos(s.q3) - pos(s.q1)}
                y="22"
                height="36"
                fill={palette[0]}
              />
              {[s.min, s.median, s.max].map((v, i) => (
                <g key={i}>
                  <line
                    x1={pos(v)}
                    x2={pos(v)}
                    y1="17"
                    y2="63"
                    stroke="currentColor"
                  />
                  <text
                    x={pos(v)}
                    y={i === 1 ? 13 : 81}
                    fill="currentColor"
                    textAnchor="middle"
                  >
                    {fmt(v)}
                  </text>
                </g>
              ))}
            </svg>
            <small>
              Q1 {fmt(s.q1)} · Q3 {fmt(s.q3)}
            </small>
          </Figure>
        ) : (
          <Empty>No variation</Empty>
        )
      ) : (
        <Plot
          type={
            plot === "Histogram" ? "bar" : plot === "Q–Q" ? "scatter" : "line"
          }
          title={plot}
          source={source}
          data={values || []}
          x={plot === "Q–Q" ? "Normal quantile" : label}
          y={plot === "Histogram" ? "Count" : plot === "Q–Q" ? label : plot}
        />
      )}
      <Raw title="All descriptive statistics" data={s} />
    </Box>
  );
}
function Properties({ d }: { d: Dataset }) {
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
export function Stats() {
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
            <Pick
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
interface AuditResult {
  components: {
    label: string;
    value: number | null;
    unit: string;
    converted: number | null;
  }[];
  reported: number | null;
  recalculated: number | null;
  difference: number | null;
  relative_difference: number | null;
  unit: string;
  warnings: string[];
  source: string;
}
export function Audit() {
  const { datasets, id, go, inspect, settings } = useApp(),
    options = datasets.filter((x) =>
      ["label", "value", "unit", "reported_total"].every((k) =>
        x.columns.includes(k),
      ),
    ),
    d = options.find((x) => x.id === (id || "length-sgcb")) || options[0];
  const family = [
    "nm um mm cm m pm",
    "ng ug mg g kg pg",
    "Da kDa MDa",
    "nL uL mL L",
    "s ms min h",
    "mol mmol umol nmol",
    "percent dimensionless fraction %",
    "nt knt",
    "bp kbp kb",
    "aa kaa",
  ]
    .map((s) => s.split(" "))
    .find((u) => u.includes(d?.units.reported_total || d?.units.value));
  const [unit, set] = useState(
      family?.includes(settings.unit) ? settings.unit : "",
    ),
    params = { dataset_id: d?.id, unit: unit || null };
  const q = useData<AuditResult>("measurements/audit", params, !!d),
    r = q.data;
  const overview = useData<Rows>("datasets/transcript-audit/rows");
  if (!d)
    return (
      <Empty>
        Import published components with label, value, unit, reported_total and
        total_unit columns.
      </Empty>
    );
  let cursor = 0;
  return (
    <>
      <details>
        <summary>Compare published transcript lengths</summary>
        <Box
          title="Primary transcript audit"
          tools={
            <a
              className="btn"
              href={base + "datasets/transcript-audit/export?format=csv"}
            >
              CSV
            </a>
          }
        >
          <p>
            Inclusive exon spans checked against Ensembl annotations. Select any
            entry to inspect its source measurements. These lengths include
            untranslated regions.
          </p>
          {overview.data ? (
            <Table
              rows={overview.data.rows.map(
                ({
                  gene,
                  transcript,
                  exons,
                  reported_nt,
                  calculated_nt,
                  difference_nt,
                }) => ({
                  gene,
                  transcript,
                  exons,
                  reported_nt,
                  calculated_nt,
                  difference_nt,
                }),
              )}
              inspect={(row) => {
                set("");
                go(
                  "Measurement Auditor",
                  "length-" + String(row.gene).toLowerCase(),
                );
              }}
            />
          ) : overview.error ? (
            <ErrorBox error={overview.error} />
          ) : (
            <Waiting />
          )}
        </Box>
      </details>
      <Box title="Published measurements" tools={<Source href={d.source} />}>
        <div className="fields">
          <Pick
            d={d}
            options={options}
            onChange={(v) => go("Measurement Auditor", v)}
          />
          <label>
            Convert to
            <input
              placeholder="Original unit"
              value={unit}
              onChange={(e) => set(e.target.value)}
            />
          </label>
        </div>
        <ErrorBox error={q.error} />
      </Box>
      {q.isPending && <Waiting />}
      {r && (
        <>
          <Box
            title={"Length accounting · " + r.unit}
            tools={
              <SaveRun
                kind="audit"
                name={d.name + " · audit"}
                params={params}
              />
            }
          >
            <Facts
              data={{
                reported: r.reported,
                recalculated: r.recalculated,
                difference: r.difference,
                relative_difference: r.relative_difference,
              }}
            />
            <Notes items={r.warnings} />
            {!!r.recalculated && (
              <Figure
                title={"Components in " + r.unit}
                source={d.name + " · " + r.components.length + " components"}
              >
                <svg viewBox="0 0 800 55" width="100%">
                  {r.components.map((c, i) => {
                    const left = cursor;
                    cursor += (800 * (c.converted ?? 0)) / r.recalculated!;
                    return (
                      <rect
                        key={i}
                        x={left}
                        width={cursor - left}
                        y="7"
                        height="38"
                        fill={palette[i % palette.length]}
                        stroke="var(--panel)"
                        onClick={() =>
                          inspect(c.label, { component: c, dataset: d })
                        }
                      >
                        <title>
                          {c.label} · {fmt(c.converted)} {r.unit}
                        </title>
                      </rect>
                    );
                  })}
                </svg>
              </Figure>
            )}
            <Raw
              title="Calculation · sum of converted components minus reported total"
              data={{ result: r, params, source: d.source }}
            />
          </Box>
          <Box title="Component measurements">
            <Table
              rows={r.components}
              inspect={(row) => inspect(String(row.label), { row, dataset: d })}
            />
          </Box>
        </>
      )}
    </>
  );
}
